from datetime import date, datetime, timezone
import random
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.assessment import (
    QuestionBankItem,
    TopicAssessmentAttempt,
    TopicAssessmentItem,
)
from app.models.gamification import XPTransaction
from app.models.user import User
from app.schemas.assessments import (
    AssessmentCatalogResponse,
    AssessmentProgressUpdate,
    AssessmentQuestionPublic,
    AssessmentReviewItem,
    TopicAssessmentHistoryItem,
    TopicAssessmentResultOut,
    TopicAssessmentSessionOut,
    TopicAssessmentStartRequest,
    TopicAssessmentSubmitRequest,
    TopicCatalogItem,
    WeeklyAssessmentCatalogOut,
    WeeklyTestCardSchema,
    WeeklyTestStartRequest,
)
from app.services.daily_weekly import (
    WEEKLY_TEST_SPECS,
    get_current_week_key,
    get_weekly_tests_overview,
)
from app.services.personalization import log_mistake, recompute_student_analytics

router = APIRouter(prefix="/assessments", tags=["Topic-Wise Assessments"])


@router.get("/catalog", response_model=AssessmentCatalogResponse)
def get_assessment_catalog(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentCatalogResponse:
    """Return available Java, DSA, and Aptitude topic assessments with real DB counts and user best scores."""
    all_questions = db.query(QuestionBankItem).all()
    completed_attempts = (
        db.query(TopicAssessmentAttempt)
        .filter(
            TopicAssessmentAttempt.user_id == current_user.id,
            TopicAssessmentAttempt.status == "completed",
        )
        .all()
    )

    attempts_by_key: dict[tuple[str, str], list[TopicAssessmentAttempt]] = {}
    for att in completed_attempts:
        attempts_by_key.setdefault((att.category, att.topic), []).append(att)

    category_counts: dict[str, int] = {}
    grouped: dict[tuple[str, str], list[QuestionBankItem]] = {}
    for q in all_questions:
        category_counts[q.category] = category_counts.get(q.category, 0) + 1
        grouped.setdefault((q.category, q.topic), []).append(q)

    topics: list[TopicCatalogItem] = []
    for (cat, topic), qs in sorted(grouped.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        subtopics = sorted({q.subtopic for q in qs})
        user_atts = attempts_by_key.get((cat, topic), [])
        topics.append(
            TopicCatalogItem(
                category=cat,
                topic=topic,
                subtopics=subtopics,
                total_questions=len(qs),
                beginner_count=sum(1 for q in qs if q.difficulty == "beginner"),
                intermediate_count=sum(1 for q in qs if q.difficulty == "intermediate"),
                advanced_count=sum(1 for q in qs if q.difficulty == "advanced"),
                attempts_count=len(user_atts),
                best_score=max((a.score_percent for a in user_atts), default=None),
            )
        )

    return AssessmentCatalogResponse(
        total_questions=len(all_questions),
        category_counts=category_counts,
        topics=topics,
    )


@router.get("/weekly", response_model=WeeklyAssessmentCatalogOut)
def get_weekly_assessments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WeeklyAssessmentCatalogOut:
    """Return this week's Java, DSA, and Aptitude benchmark tests and the student's weekly completion status."""
    overview = get_weekly_tests_overview(db, current_user.id)
    return WeeklyAssessmentCatalogOut(
        week_key=overview["week_key"],
        week_label=overview["week_label"],
        completed_count=overview["completed_count"],
        total_count=overview["total_count"],
        tests=[WeeklyTestCardSchema(**t) for t in overview["tests"]],
    )


@router.post("/weekly/start", response_model=TopicAssessmentSessionOut, status_code=status.HTTP_201_CREATED)
def start_weekly_assessment(
    payload: WeeklyTestStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TopicAssessmentSessionOut:
    """Launch a 15-20 question balanced weekly test for Java, DSA, or Aptitude."""
    week_key, _ = get_current_week_key()
    spec = next((s for s in WEEKLY_TEST_SPECS if s["category"] == payload.category), None)
    duration_minutes = spec["duration_minutes"] if spec else 20

    pool = (
        db.query(QuestionBankItem)
        .filter(QuestionBankItem.category == payload.category)
        .all()
    )
    if len(pool) < 15:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Not enough questions available for Weekly {payload.category} Test.",
        )

    target_count = min(max(15, payload.question_count), 20, len(pool))
    # Stratified round-robin sampling across all topics within this category
    by_topic: dict[str, list[QuestionBankItem]] = {}
    for q in pool:
        by_topic.setdefault(q.topic, []).append(q)
    for q_list in by_topic.values():
        random.shuffle(q_list)

    chosen: list[QuestionBankItem] = []
    topic_keys = list(by_topic.keys())
    random.shuffle(topic_keys)
    while len(chosen) < target_count:
        added_this_round = False
        for tk in topic_keys:
            if by_topic[tk] and len(chosen) < target_count:
                chosen.append(by_topic[tk].pop())
                added_this_round = True
        if not added_this_round:
            break

    attempt = TopicAssessmentAttempt(
        user_id=current_user.id,
        category=payload.category,
        topic=f"Weekly {payload.category} Test",
        assessment_type="weekly",
        week_key=week_key,
        difficulty="all",
        duration_minutes=duration_minutes,
        question_count=len(chosen),
        status="in_progress",
    )
    db.add(attempt)
    db.flush()

    for idx, q in enumerate(chosen):
        db.add(
            TopicAssessmentItem(
                attempt_id=attempt.id,
                question_id=q.id,
                order_index=idx,
                selected_option_index=None,
                marked_for_review=False,
            )
        )
    db.commit()
    db.refresh(attempt)

    return TopicAssessmentSessionOut(
        id=attempt.id,
        category=attempt.category,
        topic=attempt.topic,
        assessment_type=attempt.assessment_type,
        week_key=attempt.week_key,
        difficulty=attempt.difficulty,
        duration_minutes=attempt.duration_minutes,
        question_count=attempt.question_count,
        status=attempt.status,
        created_at=attempt.created_at,
        questions=[
            AssessmentQuestionPublic(
                item_id=item.id,
                question_id=item.question.id,
                order_index=item.order_index,
                topic=item.question.topic,
                subtopic=item.question.subtopic,
                difficulty=item.question.difficulty,
                prompt=item.question.prompt,
                code_snippet=item.question.code_snippet,
                options=item.question.options,
                selected_option_index=item.selected_option_index,
                marked_for_review=item.marked_for_review,
            )
            for item in attempt.items
        ],
    )


@router.post("/start", response_model=TopicAssessmentSessionOut, status_code=status.HTTP_201_CREATED)
def start_topic_assessment(
    payload: TopicAssessmentStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TopicAssessmentSessionOut:
    """Randomly sample questions from the database for a topic assessment without leaking answers."""
    query = db.query(QuestionBankItem).filter(
        QuestionBankItem.category == payload.category,
        QuestionBankItem.topic == payload.topic,
    )
    if payload.difficulty != "all":
        query = query.filter(QuestionBankItem.difficulty == payload.difficulty)

    pool = query.all()
    if not pool:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No questions found for {payload.category} -> {payload.topic} ({payload.difficulty}).",
        )

    sample_size = min(payload.question_count, len(pool))
    chosen = random.sample(pool, sample_size)

    attempt = TopicAssessmentAttempt(
        user_id=current_user.id,
        category=payload.category,
        topic=payload.topic,
        difficulty=payload.difficulty,
        duration_minutes=payload.duration_minutes,
        question_count=sample_size,
        status="in_progress",
    )
    db.add(attempt)
    db.flush()

    created_items: list[TopicAssessmentItem] = []
    for idx, q in enumerate(chosen):
        item = TopicAssessmentItem(
            attempt_id=attempt.id,
            question_id=q.id,
            order_index=idx,
            selected_option_index=None,
            marked_for_review=False,
        )
        db.add(item)
        created_items.append(item)

    db.commit()
    db.refresh(attempt)

    return TopicAssessmentSessionOut(
        id=attempt.id,
        category=attempt.category,
        topic=attempt.topic,
        difficulty=attempt.difficulty,
        duration_minutes=attempt.duration_minutes,
        question_count=attempt.question_count,
        status=attempt.status,
        created_at=attempt.created_at,
        questions=[
            AssessmentQuestionPublic(
                item_id=item.id,
                question_id=item.question.id,
                order_index=item.order_index,
                topic=item.question.topic,
                subtopic=item.question.subtopic,
                difficulty=item.question.difficulty,
                prompt=item.question.prompt,
                code_snippet=item.question.code_snippet,
                options=item.question.options,
                selected_option_index=item.selected_option_index,
                marked_for_review=item.marked_for_review,
            )
            for item in attempt.items
        ],
    )


@router.patch("/{attempt_id}/progress", status_code=status.HTTP_204_NO_CONTENT)
def update_assessment_progress(
    attempt_id: int,
    payload: AssessmentProgressUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Persist selected answer or review flag as the student navigates questions."""
    attempt = (
        db.query(TopicAssessmentAttempt)
        .filter(
            TopicAssessmentAttempt.id == attempt_id,
            TopicAssessmentAttempt.user_id == current_user.id,
        )
        .first()
    )
    if not attempt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment attempt not found.")
    if attempt.status == "completed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Assessment already submitted.")

    item = (
        db.query(TopicAssessmentItem)
        .filter(
            TopicAssessmentItem.id == payload.item_id,
            TopicAssessmentItem.attempt_id == attempt.id,
        )
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question item not found.")

    if payload.selected_option_index is not None:
        item.selected_option_index = payload.selected_option_index
    if payload.marked_for_review is not None:
        item.marked_for_review = payload.marked_for_review
    db.commit()


@router.post("/{attempt_id}/submit", response_model=TopicAssessmentResultOut)
def submit_topic_assessment(
    attempt_id: int,
    payload: TopicAssessmentSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TopicAssessmentResultOut:
    """Grade a topic assessment on the server, record mistakes/analytics, and return explanations."""
    attempt = (
        db.query(TopicAssessmentAttempt)
        .filter(
            TopicAssessmentAttempt.id == attempt_id,
            TopicAssessmentAttempt.user_id == current_user.id,
        )
        .first()
    )
    if not attempt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment attempt not found.")
    if attempt.status == "completed":
        return _build_result_response(attempt)

    incoming = {a.item_id: a for a in payload.answers}
    correct = 0
    incorrect = 0
    unanswered = 0

    for item in attempt.items:
        if item.id in incoming:
            ans = incoming[item.id]
            item.selected_option_index = ans.selected_option_index
            item.marked_for_review = ans.marked_for_review

        chosen = item.selected_option_index
        q = item.question
        if chosen is None:
            unanswered += 1
            item.is_correct = False
            log_mistake(db, current_user.id, q.topic, attempt.category, f"Unanswered: {q.subtopic}")
        elif chosen == q.correct_option_index:
            correct += 1
            item.is_correct = True
        else:
            incorrect += 1
            item.is_correct = False
            log_mistake(db, current_user.id, q.topic, attempt.category, q.mistake_tag)

    total = len(attempt.items)
    score_pct = round((correct / total) * 100.0, 1) if total > 0 else 0.0
    today_str = date.today().isoformat()

    if attempt.assessment_type == "weekly":
        wk = attempt.week_key or get_current_week_key()[0]
        ref_key = f"weekly:{wk}:{attempt.category}"
        src_type = "weekly_test"
        base_xp = max(30, round((score_pct / 100.0) * 120))
        desc = f"Completed Weekly {attempt.category} Benchmark ({wk}, {score_pct}%)"
    elif attempt.assessment_type == "aptitude_speed":
        ref_key = f"daily_game:aptitude_speed:{today_str}"
        src_type = "daily_game"
        base_xp = 50 if score_pct >= 40.0 else 15
        desc = f"Daily Aptitude Speed Test ({score_pct}%)"
    elif attempt.assessment_type == "weak_topic":
        ref_key = f"daily_game:weak_topic:{today_str}"
        src_type = "daily_game"
        base_xp = 60 if score_pct >= 40.0 else 15
        desc = f"Daily Weak-Topic Challenge ({attempt.topic}, {score_pct}%)"
    else:
        ref_key = f"topic_assess:{attempt.category}:{attempt.topic}:{today_str}"
        src_type = "assessment"
        base_xp = max(10, round((score_pct / 100.0) * (total * 8)))
        desc = f"Completed {attempt.category}: {attempt.topic} ({score_pct}%)"

    already_claimed = (
        db.query(XPTransaction)
        .filter(XPTransaction.user_id == current_user.id, XPTransaction.reference_key == ref_key)
        .count()
        > 0
    )
    xp_award = 0 if already_claimed else base_xp

    attempt.status = "completed"
    attempt.correct_count = correct
    attempt.incorrect_count = incorrect
    attempt.unanswered_count = unanswered
    attempt.score_percent = score_pct
    attempt.time_taken_seconds = payload.time_taken_seconds
    attempt.timed_out = payload.timed_out
    attempt.xp_earned = xp_award
    attempt.completed_at = datetime.now(timezone.utc)
    db.flush()

    unlocked = recompute_student_analytics(
        db,
        current_user.id,
        xp_earned=xp_award,
        xp_source_type=src_type,
        xp_ref_key=ref_key,
        xp_description=desc,
        record_activity=True,
    )
    db.refresh(attempt)
    return _build_result_response(attempt, unlocked)


@router.get("/history", response_model=list[TopicAssessmentHistoryItem])
def list_assessment_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TopicAssessmentHistoryItem]:
    rows = (
        db.query(TopicAssessmentAttempt)
        .filter(
            TopicAssessmentAttempt.user_id == current_user.id,
            TopicAssessmentAttempt.status == "completed",
        )
        .order_by(TopicAssessmentAttempt.created_at.desc())
        .limit(40)
        .all()
    )
    return [
        TopicAssessmentHistoryItem(
            id=r.id,
            category=r.category,
            topic=r.topic,
            assessment_type=r.assessment_type,
            week_key=r.week_key,
            difficulty=r.difficulty,
            question_count=r.question_count,
            score_percent=r.score_percent,
            correct_count=r.correct_count,
            incorrect_count=r.incorrect_count,
            unanswered_count=r.unanswered_count,
            time_taken_seconds=r.time_taken_seconds,
            timed_out=r.timed_out,
            xp_earned=r.xp_earned,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.get("/{attempt_id}", response_model=TopicAssessmentResultOut)
def get_assessment_attempt(
    attempt_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TopicAssessmentResultOut:
    attempt = (
        db.query(TopicAssessmentAttempt)
        .filter(
            TopicAssessmentAttempt.id == attempt_id,
            TopicAssessmentAttempt.user_id == current_user.id,
        )
        .first()
    )
    if not attempt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment attempt not found.")
    if attempt.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Answers and explanations are only available after submitting the assessment.",
        )
    return _build_result_response(attempt)


def _build_result_response(
    attempt: TopicAssessmentAttempt,
    newly_unlocked_badges: list[str] | None = None,
) -> TopicAssessmentResultOut:
    return TopicAssessmentResultOut(
        id=attempt.id,
        category=attempt.category,
        topic=attempt.topic,
        assessment_type=attempt.assessment_type,
        week_key=attempt.week_key,
        difficulty=attempt.difficulty,
        duration_minutes=attempt.duration_minutes,
        question_count=attempt.question_count,
        score_percent=attempt.score_percent,
        correct_count=attempt.correct_count,
        incorrect_count=attempt.incorrect_count,
        unanswered_count=attempt.unanswered_count,
        time_taken_seconds=attempt.time_taken_seconds,
        timed_out=attempt.timed_out,
        xp_earned=attempt.xp_earned,
        created_at=attempt.created_at,
        completed_at=attempt.completed_at,
        newly_unlocked_badges=newly_unlocked_badges or [],
        review=[
            AssessmentReviewItem(
                item_id=item.id,
                order_index=item.order_index,
                topic=item.question.topic,
                subtopic=item.question.subtopic,
                difficulty=item.question.difficulty,
                prompt=item.question.prompt,
                code_snippet=item.question.code_snippet,
                options=item.question.options,
                selected_option_index=item.selected_option_index,
                correct_option_index=item.question.correct_option_index,
                is_correct=bool(item.is_correct),
                marked_for_review=item.marked_for_review,
                explanation=item.question.explanation,
            )
            for item in attempt.items
        ],
    )
