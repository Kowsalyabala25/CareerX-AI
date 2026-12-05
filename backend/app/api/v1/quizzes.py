from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.quiz import Quiz, QuizAttempt, QuizQuestionResponse
from app.models.user import User
from app.schemas.stage2 import (
    QuizAttemptResultOut,
    QuizAttemptSummaryOut,
    QuizDetailOut,
    QuizQuestionPublic,
    QuizQuestionReview,
    QuizSubmitRequest,
    QuizSummaryOut,
)
from app.services.personalization import log_mistake, recompute_student_analytics

router = APIRouter(prefix="/quizzes", tags=["Quiz System"])


@router.get("", response_model=list[QuizSummaryOut])
def list_quizzes(
    category: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[QuizSummaryOut]:
    query = db.query(Quiz)
    if category and category != "all":
        query = query.filter(Quiz.category == category)
    quizzes = query.order_by(Quiz.id.asc()).all()

    attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == current_user.id)
        .all()
    )
    by_quiz: dict[int, list[QuizAttempt]] = {}
    for att in attempts:
        by_quiz.setdefault(att.quiz_id, []).append(att)

    out: list[QuizSummaryOut] = []
    for quiz in quizzes:
        q_attempts = by_quiz.get(quiz.id, [])
        out.append(
            QuizSummaryOut(
                id=quiz.id,
                slug=quiz.slug,
                title=quiz.title,
                category=quiz.category,
                topic=quiz.topic,
                difficulty=quiz.difficulty,
                duration_minutes=quiz.duration_minutes,
                description=quiz.description,
                xp_reward=quiz.xp_reward,
                question_count=len(quiz.questions),
                attempts_count=len(q_attempts),
                best_score=max((a.score_percent for a in q_attempts), default=None),
            )
        )
    return out


@router.get("/history/all", response_model=list[QuizAttemptSummaryOut])
def list_quiz_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[QuizAttemptSummaryOut]:
    attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == current_user.id)
        .order_by(QuizAttempt.created_at.desc())
        .limit(30)
        .all()
    )
    return [
        QuizAttemptSummaryOut(
            id=att.id,
            quiz_slug=att.quiz.slug if att.quiz else "",
            quiz_title=att.quiz.title if att.quiz else "",
            category=att.quiz.category if att.quiz else "",
            score_percent=att.score_percent,
            correct_count=att.correct_count,
            total_questions=att.total_questions,
            time_taken_seconds=att.time_taken_seconds,
            timed_out=att.timed_out,
            xp_earned=att.xp_earned,
            created_at=att.created_at,
        )
        for att in attempts
    ]


@router.get("/attempts/{attempt_id}", response_model=QuizAttemptResultOut)
def get_quiz_attempt_detail(
    attempt_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuizAttemptResultOut:
    att = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.id == attempt_id, QuizAttempt.user_id == current_user.id)
        .first()
    )
    if not att:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attempt not found.")

    review = [
        QuizQuestionReview(
            question_id=resp.question_id,
            prompt=resp.question.prompt,
            code_snippet=resp.question.code_snippet,
            options=resp.question.options,
            selected_option_index=resp.selected_option_index,
            correct_option_index=resp.question.correct_option_index,
            is_correct=resp.is_correct,
            explanation=resp.question.explanation,
            topic=resp.question.topic,
        )
        for resp in att.responses
        if resp.question
    ]

    return QuizAttemptResultOut(
        id=att.id,
        quiz_slug=att.quiz.slug if att.quiz else "",
        quiz_title=att.quiz.title if att.quiz else "",
        category=att.quiz.category if att.quiz else "",
        score_percent=att.score_percent,
        correct_count=att.correct_count,
        total_questions=att.total_questions,
        time_taken_seconds=att.time_taken_seconds,
        timed_out=att.timed_out,
        xp_earned=att.xp_earned,
        created_at=att.created_at,
        review=review,
    )


@router.get("/{slug}", response_model=QuizDetailOut)
def get_quiz_detail(
    slug: str,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuizDetailOut:
    quiz = db.query(Quiz).filter(Quiz.slug == slug).first()
    if not quiz:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found.")

    return QuizDetailOut(
        id=quiz.id,
        slug=quiz.slug,
        title=quiz.title,
        category=quiz.category,
        topic=quiz.topic,
        difficulty=quiz.difficulty,
        duration_minutes=quiz.duration_minutes,
        description=quiz.description,
        xp_reward=quiz.xp_reward,
        questions=[
            QuizQuestionPublic(
                id=q.id,
                prompt=q.prompt,
                code_snippet=q.code_snippet,
                options=q.options,
                topic=q.topic,
            )
            for q in quiz.questions
        ],
    )


@router.post("/{slug}/submit", response_model=QuizAttemptResultOut)
def submit_quiz_attempt(
    slug: str,
    payload: QuizSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuizAttemptResultOut:
    quiz = db.query(Quiz).filter(Quiz.slug == slug).first()
    if not quiz:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found.")

    answers_map = {a.question_id: a.selected_option_index for a in payload.answers}
    total_q = len(quiz.questions)
    correct_count = 0

    already_completed_quiz = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == current_user.id, QuizAttempt.quiz_id == quiz.id)
        .count()
        > 0
    )

    attempt = QuizAttempt(
        user_id=current_user.id,
        quiz_id=quiz.id,
        score_percent=0.0,
        correct_count=0,
        total_questions=total_q,
        time_taken_seconds=payload.time_taken_seconds,
        timed_out=payload.timed_out,
        xp_earned=0,
    )
    db.add(attempt)
    db.flush()

    domain_label = "Aptitude" if quiz.category == "aptitude" else "CS Core"
    review_items: list[QuizQuestionReview] = []

    for q in quiz.questions:
        chosen = answers_map.get(q.id)
        is_correct = chosen is not None and chosen == q.correct_option_index
        if is_correct:
            correct_count += 1
        else:
            log_mistake(db, current_user.id, q.topic, domain_label, q.mistake_tag)

        db.add(
            QuizQuestionResponse(
                attempt_id=attempt.id,
                question_id=q.id,
                selected_option_index=chosen,
                is_correct=is_correct,
            )
        )
        review_items.append(
            QuizQuestionReview(
                question_id=q.id,
                prompt=q.prompt,
                code_snippet=q.code_snippet,
                options=q.options,
                selected_option_index=chosen,
                correct_option_index=q.correct_option_index,
                is_correct=is_correct,
                explanation=q.explanation,
                topic=q.topic,
            )
        )

    score_pct = round((correct_count / total_q) * 100.0, 1) if total_q > 0 else 0.0
    xp_earned = max(10, round((score_pct / 100.0) * quiz.xp_reward)) if not already_completed_quiz else 0
    attempt.correct_count = correct_count
    attempt.score_percent = score_pct
    attempt.xp_earned = xp_earned

    unlocked_badges = recompute_student_analytics(
        db,
        current_user.id,
        xp_earned=xp_earned,
        xp_source_type="quiz",
        xp_ref_key=f"quiz:{quiz.id}",
        xp_description=f"Completed Quiz: {quiz.title}",
        record_activity=True,
    )
    db.refresh(attempt)

    return QuizAttemptResultOut(
        id=attempt.id,
        quiz_slug=quiz.slug,
        quiz_title=quiz.title,
        category=quiz.category,
        score_percent=attempt.score_percent,
        correct_count=attempt.correct_count,
        total_questions=attempt.total_questions,
        time_taken_seconds=attempt.time_taken_seconds,
        timed_out=attempt.timed_out,
        xp_earned=attempt.xp_earned,
        created_at=attempt.created_at,
        newly_unlocked_badges=unlocked_badges,
        review=review_items,
    )
