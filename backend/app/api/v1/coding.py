from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.coding import CodingProblem, CodingSubmission
from app.models.user import User
from app.schemas.stage2 import (
    CodeRunRequest,
    CodeRunResponse,
    CodeSubmitRequest,
    CodingProblemDetail,
    CodingProblemSummary,
    CodingSubmissionOut,
    TestCaseResultOut,
    VisibleTestCase,
)
from app.services.code_executor import evaluate_test_cases, execute_code
from app.services.personalization import log_mistake, recompute_student_analytics

router = APIRouter(prefix="/coding", tags=["Coding Practice"])


@router.get("/problems", response_model=list[CodingProblemSummary])
def list_coding_problems(
    difficulty: str | None = Query(default=None),
    topic: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CodingProblemSummary]:
    query = db.query(CodingProblem)
    if difficulty and difficulty != "all":
        query = query.filter(CodingProblem.difficulty == difficulty)
    if topic and topic != "all":
        query = query.filter(CodingProblem.topic == topic)

    problems = query.order_by(CodingProblem.id.asc()).all()
    submissions = (
        db.query(CodingSubmission)
        .filter(CodingSubmission.user_id == current_user.id)
        .all()
    )

    subs_by_prob: dict[int, list[CodingSubmission]] = {}
    for sub in submissions:
        subs_by_prob.setdefault(sub.problem_id, []).append(sub)

    result: list[CodingProblemSummary] = []
    for prob in problems:
        prob_subs = subs_by_prob.get(prob.id, [])
        solved = any(s.is_accepted for s in prob_subs)
        best_acc = max((s.accuracy_percent for s in prob_subs), default=None)
        result.append(
            CodingProblemSummary(
                id=prob.id,
                slug=prob.slug,
                title=prob.title,
                difficulty=prob.difficulty,
                topic=prob.topic,
                subtopic=prob.subtopic,
                xp_reward=prob.xp_reward,
                solved=solved,
                best_accuracy=best_acc,
                attempts_count=len(prob_subs),
            )
        )
    return result


@router.get("/problems/{slug}", response_model=CodingProblemDetail)
def get_coding_problem(
    slug: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CodingProblemDetail:
    prob = db.query(CodingProblem).filter(CodingProblem.slug == slug).first()
    if not prob:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found.")

    solved = (
        db.query(CodingSubmission)
        .filter(
            CodingSubmission.user_id == current_user.id,
            CodingSubmission.problem_id == prob.id,
            CodingSubmission.is_accepted.is_(True),
        )
        .count()
        > 0
    )

    sample_cases = [
        VisibleTestCase(input=tc["input"], expected=tc["expected"])
        for tc in prob.test_cases
        if not tc.get("is_hidden", False)
    ]

    return CodingProblemDetail(
        id=prob.id,
        slug=prob.slug,
        title=prob.title,
        difficulty=prob.difficulty,
        topic=prob.topic,
        subtopic=prob.subtopic,
        description=prob.description,
        input_format=prob.input_format,
        output_format=prob.output_format,
        constraints=prob.constraints,
        hints=prob.hints,
        explanation=prob.explanation,
        time_complexity=prob.time_complexity,
        space_complexity=prob.space_complexity,
        starter_code=prob.starter_code,
        sample_test_cases=sample_cases,
        total_test_cases=len(prob.test_cases),
        xp_reward=prob.xp_reward,
        solved=solved,
    )


@router.post("/problems/{slug}/run", response_model=CodeRunResponse)
async def run_problem_code(
    slug: str,
    payload: CodeRunRequest,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CodeRunResponse:
    prob = db.query(CodingProblem).filter(CodingProblem.slug == slug).first()
    if not prob:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found.")

    if payload.custom_stdin is not None:
        res = await execute_code(payload.language, payload.source_code, payload.custom_stdin)
        return CodeRunResponse(
            status=res.status,
            engine=res.engine,
            runtime_ms=res.runtime_ms,
            stdout=res.stdout,
            stderr=res.stderr,
            compile_output=res.compile_output,
        )

    visible_cases = [tc for tc in prob.test_cases if not tc.get("is_hidden", False)]
    eval_summary = await evaluate_test_cases(
        payload.language,
        payload.source_code,
        visible_cases,
        include_hidden_io=True,
    )

    return CodeRunResponse(
        status=eval_summary["status"],
        engine=eval_summary["engine"],
        runtime_ms=eval_summary["runtime_ms"],
        compile_output=eval_summary["error_message"]
        if eval_summary["status"] == "compilation_error"
        else "",
        stderr=eval_summary["error_message"]
        if eval_summary["status"] != "compilation_error"
        else "",
        results=[TestCaseResultOut(**r) for r in eval_summary["results"]],
    )


@router.post("/problems/{slug}/submit", response_model=CodingSubmissionOut)
async def submit_problem_solution(
    slug: str,
    payload: CodeSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CodingSubmissionOut:
    prob = db.query(CodingProblem).filter(CodingProblem.slug == slug).first()
    if not prob:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Problem not found.")

    already_solved = (
        db.query(CodingSubmission)
        .filter(
            CodingSubmission.user_id == current_user.id,
            CodingSubmission.problem_id == prob.id,
            CodingSubmission.is_accepted.is_(True),
        )
        .count()
        > 0
    )

    eval_summary = await evaluate_test_cases(
        payload.language,
        payload.source_code,
        prob.test_cases,
        include_hidden_io=False,
    )

    submission = CodingSubmission(
        user_id=current_user.id,
        problem_id=prob.id,
        language=payload.language,
        source_code=payload.source_code,
        status=eval_summary["status"],
        passed_tests=eval_summary["passed_tests"],
        total_tests=eval_summary["total_tests"],
        accuracy_percent=eval_summary["accuracy_percent"],
        runtime_ms=eval_summary["runtime_ms"],
        time_taken_seconds=payload.time_taken_seconds,
        error_message=eval_summary["error_message"],
        test_results=eval_summary["results"],
        is_accepted=eval_summary["is_accepted"],
        execution_engine=eval_summary["engine"],
    )
    db.add(submission)
    db.flush()

    if not eval_summary["is_accepted"]:
        pattern_map = {
            "compilation_error": f"{payload.language.upper()} Syntax / Compile Error",
            "runtime_error": "Runtime Exception / Memory Fault",
            "time_limit": "Suboptimal Time Complexity (TLE)",
            "wrong_answer": "Edge Case / Boundary Logic Error",
        }
        log_mistake(
            db,
            current_user.id,
            prob.topic,
            "Coding",
            pattern_map.get(eval_summary["status"], "Logic Error"),
        )

    xp_earned = prob.xp_reward if (eval_summary["is_accepted"] and not already_solved) else 0
    unlocked_badges = recompute_student_analytics(
        db,
        current_user.id,
        xp_earned=xp_earned,
        xp_source_type="coding",
        xp_ref_key=f"coding:{prob.id}" if eval_summary["is_accepted"] else None,
        xp_description=f"Solved Coding Problem: {prob.title}",
        record_activity=bool(eval_summary["is_accepted"]),
    )
    db.refresh(submission)

    return CodingSubmissionOut(
        id=submission.id,
        problem_id=submission.problem_id,
        problem_slug=prob.slug,
        problem_title=prob.title,
        language=submission.language,
        status=submission.status,
        passed_tests=submission.passed_tests,
        total_tests=submission.total_tests,
        accuracy_percent=submission.accuracy_percent,
        runtime_ms=submission.runtime_ms,
        time_taken_seconds=submission.time_taken_seconds,
        error_message=submission.error_message,
        is_accepted=submission.is_accepted,
        execution_engine=submission.execution_engine,
        created_at=submission.created_at,
        test_results=[TestCaseResultOut(**r) for r in submission.test_results],
        source_code=submission.source_code,
        newly_unlocked_badges=unlocked_badges,
    )


@router.get("/submissions", response_model=list[CodingSubmissionOut])
def list_user_submissions(
    problem_slug: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CodingSubmissionOut]:
    query = db.query(CodingSubmission).filter(CodingSubmission.user_id == current_user.id)
    if problem_slug:
        prob = db.query(CodingProblem).filter(CodingProblem.slug == problem_slug).first()
        if prob:
            query = query.filter(CodingSubmission.problem_id == prob.id)

    subs = query.order_by(CodingSubmission.created_at.desc()).limit(30).all()
    out: list[CodingSubmissionOut] = []
    for sub in subs:
        out.append(
            CodingSubmissionOut(
                id=sub.id,
                problem_id=sub.problem_id,
                problem_slug=sub.problem.slug if sub.problem else "",
                problem_title=sub.problem.title if sub.problem else "",
                language=sub.language,
                status=sub.status,
                passed_tests=sub.passed_tests,
                total_tests=sub.total_tests,
                accuracy_percent=sub.accuracy_percent,
                runtime_ms=sub.runtime_ms,
                time_taken_seconds=sub.time_taken_seconds,
                error_message=sub.error_message,
                is_accepted=sub.is_accepted,
                execution_engine=sub.execution_engine,
                created_at=sub.created_at,
                test_results=[TestCaseResultOut(**r) for r in sub.test_results],
                source_code=sub.source_code,
            )
        )
    return out
