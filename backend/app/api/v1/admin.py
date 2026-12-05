from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.database import get_db
from app.models.ai import InterviewSession
from app.models.coding import CodingProblem, CodingSubmission
from app.models.gamification import GamifiedChallenge
from app.models.quiz import Quiz, QuizAttempt, QuizQuestion
from app.models.resume import ATSAnalysisReport
from app.models.user import StudentProfile, User
from app.schemas.stage4 import (
    AdminChallengeCreate,
    AdminCodingQuestionCreate,
    AdminPlatformAnalyticsOut,
    AdminQuizCreate,
    AdminStudentOut,
    AdminStudentUpdate,
)

router = APIRouter(prefix="/admin", tags=["Admin Dashboard"])


@router.get("/analytics", response_model=AdminPlatformAnalyticsOut)
def get_platform_analytics(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminPlatformAnalyticsOut:
    total_students = db.query(User).filter(User.role == "student").count()
    active_students = db.query(User).filter(User.role == "student", User.is_active.is_(True)).count()
    total_questions = db.query(CodingProblem).count()
    total_subs = db.query(CodingSubmission).count()
    accepted_subs = db.query(CodingSubmission).filter(CodingSubmission.is_accepted.is_(True)).count()
    total_quizzes = db.query(Quiz).count()
    total_quiz_attempts = db.query(QuizAttempt).count()
    total_challenges = db.query(GamifiedChallenge).count()
    total_interviews = db.query(InterviewSession).count()
    total_ats = db.query(ATSAnalysisReport).count()
    avg_readiness = (
        db.query(func.avg(StudentProfile.overall_readiness_score))
        .join(User, User.id == StudentProfile.user_id)
        .filter(User.role == "student")
        .scalar()
        or 0.0
    )

    return AdminPlatformAnalyticsOut(
        total_students=total_students,
        active_students=active_students,
        total_coding_questions=total_questions,
        total_coding_submissions=total_subs,
        accepted_submissions=accepted_subs,
        total_quizzes=total_quizzes,
        total_quiz_attempts=total_quiz_attempts,
        total_gamified_challenges=total_challenges,
        total_mock_interviews=total_interviews,
        total_ats_scans=total_ats,
        avg_readiness_score=round(float(avg_readiness), 1),
    )


@router.get("/students", response_model=list[AdminStudentOut])
def list_students(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminStudentOut]:
    rows = (
        db.query(User, StudentProfile)
        .outerjoin(StudentProfile, StudentProfile.user_id == User.id)
        .order_by(User.created_at.desc())
        .all()
    )
    return [
        AdminStudentOut(
            id=u.id,
            full_name=u.full_name,
            email=u.email,
            role=u.role,
            is_active=u.is_active,
            college=p.college if p else "",
            target_role=p.target_role if p else "",
            overall_readiness_score=round(p.overall_readiness_score, 1) if p else 0.0,
            xp_points=p.xp_points if p else 0,
            streak_days=p.streak_days if p else 0,
            created_at=u.created_at,
        )
        for u, p in rows
    ]


@router.patch("/students/{user_id}", response_model=AdminStudentOut)
def update_student_account(
    user_id: int,
    payload: AdminStudentUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminStudentOut:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if user.id == admin_user.id and payload.is_active is False:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot deactivate your own admin account.")

    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.role is not None:
        user.role = payload.role
    db.commit()
    db.refresh(user)
    p = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    return AdminStudentOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        college=p.college if p else "",
        target_role=p.target_role if p else "",
        overall_readiness_score=round(p.overall_readiness_score, 1) if p else 0.0,
        xp_points=p.xp_points if p else 0,
        streak_days=p.streak_days if p else 0,
        created_at=user.created_at,
    )


@router.get("/questions")
def admin_list_questions(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict]:
    items = db.query(CodingProblem).order_by(CodingProblem.id.desc()).all()
    return [
        {
            "id": p.id,
            "slug": p.slug,
            "title": p.title,
            "difficulty": p.difficulty,
            "topic": p.topic,
            "xp_reward": p.xp_reward,
        }
        for p in items
    ]


@router.post("/questions", status_code=status.HTTP_201_CREATED)
def admin_create_question(
    payload: AdminCodingQuestionCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    if db.query(CodingProblem).filter(CodingProblem.slug == payload.slug).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Question slug already exists.")

    problem = CodingProblem(
        slug=payload.slug.strip(),
        title=payload.title.strip(),
        difficulty=payload.difficulty,
        topic=payload.topic.strip(),
        description=payload.description.strip(),
        input_format=payload.input_format.strip(),
        output_format=payload.output_format.strip(),
        constraints=payload.constraints.strip(),
        hints=["Break down the problem into smaller sub-steps."],
        explanation="Admin-curated coding problem.",
        time_complexity="O(n)",
        space_complexity="O(1)",
        xp_reward=payload.xp_reward,
        starter_code={
            "python": "# Write your Python solution\n",
            "java": "import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n    }\n}\n",
            "c": "#include <stdio.h>\nint main(void) {\n    return 0;\n}\n",
            "cpp": "#include <iostream>\nusing namespace std;\nint main() {\n    return 0;\n}\n",
        },
        test_cases=[
            {"input": payload.sample_input, "expected": payload.sample_expected, "is_hidden": False}
        ],
    )
    db.add(problem)
    db.commit()
    db.refresh(problem)
    return {
        "id": problem.id,
        "slug": problem.slug,
        "title": problem.title,
        "difficulty": problem.difficulty,
        "topic": problem.topic,
        "xp_reward": problem.xp_reward,
    }


@router.delete("/questions/{problem_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_question(
    problem_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> None:
    prob = db.query(CodingProblem).filter(CodingProblem.id == problem_id).first()
    if not prob:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
    db.delete(prob)
    db.commit()


@router.get("/quizzes")
def admin_list_quizzes(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict]:
    items = db.query(Quiz).order_by(Quiz.id.desc()).all()
    return [
        {
            "id": q.id,
            "slug": q.slug,
            "title": q.title,
            "category": q.category,
            "topic": q.topic,
            "duration_minutes": q.duration_minutes,
            "question_count": len(q.questions),
        }
        for q in items
    ]


@router.post("/quizzes", status_code=status.HTTP_201_CREATED)
def admin_create_quiz(
    payload: AdminQuizCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    if db.query(Quiz).filter(Quiz.slug == payload.slug).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Quiz slug already exists.")

    quiz = Quiz(
        slug=payload.slug.strip(),
        title=payload.title.strip(),
        category=payload.category,
        topic=payload.topic.strip(),
        difficulty=payload.difficulty,
        duration_minutes=payload.duration_minutes,
        description=payload.description.strip(),
        xp_reward=payload.xp_reward,
    )
    db.add(quiz)
    db.flush()
    for idx, q in enumerate(payload.questions):
        db.add(
            QuizQuestion(
                quiz_id=quiz.id,
                prompt=q.prompt.strip(),
                options=q.options,
                correct_option_index=q.correct_option_index,
                explanation=q.explanation.strip(),
                topic=q.topic.strip(),
                order_index=idx,
            )
        )
    db.commit()
    db.refresh(quiz)
    return {
        "id": quiz.id,
        "slug": quiz.slug,
        "title": quiz.title,
        "category": quiz.category,
        "topic": quiz.topic,
        "duration_minutes": quiz.duration_minutes,
        "question_count": len(payload.questions),
    }


@router.delete("/quizzes/{quiz_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_quiz(
    quiz_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> None:
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found.")
    db.delete(quiz)
    db.commit()


@router.get("/content")
def admin_list_learning_content(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict]:
    items = db.query(GamifiedChallenge).order_by(GamifiedChallenge.id.desc()).all()
    return [
        {
            "id": c.id,
            "slug": c.slug,
            "title": c.title,
            "challenge_type": c.challenge_type,
            "language": c.language,
            "topic": c.topic,
            "xp_reward": c.xp_reward,
        }
        for c in items
    ]


@router.post("/content", status_code=status.HTTP_201_CREATED)
def admin_create_learning_content(
    payload: AdminChallengeCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    if db.query(GamifiedChallenge).filter(GamifiedChallenge.slug == payload.slug).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Challenge slug already exists.")

    ch = GamifiedChallenge(
        slug=payload.slug.strip(),
        title=payload.title.strip(),
        challenge_type=payload.challenge_type,
        language=payload.language,
        difficulty=payload.difficulty,
        topic=payload.topic.strip(),
        prompt=payload.prompt.strip(),
        code_snippet=payload.code_snippet,
        options=payload.options,
        correct_option_index=payload.correct_option_index,
        explanation=payload.explanation.strip(),
        xp_reward=payload.xp_reward,
    )
    db.add(ch)
    db.commit()
    db.refresh(ch)
    return {
        "id": ch.id,
        "slug": ch.slug,
        "title": ch.title,
        "challenge_type": ch.challenge_type,
        "language": ch.language,
        "topic": ch.topic,
        "xp_reward": ch.xp_reward,
    }


@router.delete("/content/{challenge_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_learning_content(
    challenge_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> None:
    ch = db.query(GamifiedChallenge).filter(GamifiedChallenge.id == challenge_id).first()
    if not ch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning item not found.")
    db.delete(ch)
    db.commit()
