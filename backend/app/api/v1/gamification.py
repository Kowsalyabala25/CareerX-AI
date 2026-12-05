from datetime import date
import random
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.assessment import (
    QuestionBankItem,
    TopicAssessmentAttempt,
    TopicAssessmentItem,
)
from app.models.gamification import (
    Badge,
    ChallengeAttempt,
    GamifiedChallenge,
    UserBadge,
    XPTransaction,
)
from app.models.user import StudentProfile, User
from app.schemas.assessments import AssessmentQuestionPublic, TopicAssessmentSessionOut
from app.schemas.stage2 import (
    BadgeOut,
    ChallengeSubmitRequest,
    ChallengeSubmitResultOut,
    DailyQuickGameStartRequest,
    GamificationOverviewOut,
    GamifiedChallengeOut,
    LeaderboardEntryOut,
    TestCaseResultOut,
)
from app.services.code_executor import evaluate_test_cases
from app.services.daily_weekly import _pick_weak_topic_target, get_daily_games_overview
from app.services.personalization import (
    XP_EARNING_RULES,
    compute_level_info,
    get_weekly_calendar,
    log_mistake,
    recompute_streaks_from_logs,
    recompute_student_analytics,
    sync_profile_xp_from_ledger,
)

router = APIRouter(prefix="/gamification", tags=["Gamified Learning"])


def _build_leaderboard(db: Session, current_user_id: int) -> list[LeaderboardEntryOut]:
    rows = (
        db.query(User, StudentProfile)
        .join(StudentProfile, StudentProfile.user_id == User.id)
        .order_by(
            StudentProfile.xp_points.desc(),
            StudentProfile.overall_readiness_score.desc(),
        )
        .limit(10)
        .all()
    )
    return [
        LeaderboardEntryOut(
            rank=idx,
            full_name=user.full_name,
            college=profile.college or "CareerX Scholar",
            xp_points=profile.xp_points,
            streak_days=profile.streak_days,
            overall_readiness_score=round(profile.overall_readiness_score, 1),
            is_current_user=(user.id == current_user_id),
        )
        for idx, (user, profile) in enumerate(rows, start=1)
    ]


@router.get("/overview", response_model=GamificationOverviewOut)
def get_gamification_overview(
    challenge_type: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GamificationOverviewOut:
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )
    query = db.query(GamifiedChallenge)
    if challenge_type and challenge_type != "all":
        query = query.filter(GamifiedChallenge.challenge_type == challenge_type)
    challenges = query.order_by(
        GamifiedChallenge.is_daily_featured.desc(), GamifiedChallenge.id.asc()
    ).all()

    completed_ids = {
        a.challenge_id
        for a in db.query(ChallengeAttempt)
        .filter(ChallengeAttempt.user_id == current_user.id, ChallengeAttempt.is_correct.is_(True))
        .all()
    }

    all_badges = db.query(Badge).order_by(Badge.id.asc()).all()
    earned_map = {
        ub.badge_id: ub.earned_at
        for ub in db.query(UserBadge).filter(UserBadge.user_id == current_user.id).all()
    }

    if profile and not current_user.is_demo:
        recompute_streaks_from_logs(db, profile)
        sync_profile_xp_from_ledger(db, profile)
        db.commit()

    weekly_cal = get_weekly_calendar(db, current_user.id)
    today_str = date.today().isoformat()
    streak_active_today = any(d["date"] == today_str and d["completed"] for d in weekly_cal)
    xp_val = profile.xp_points if profile else 0
    level_info = compute_level_info(xp_val)
    xp_txs = (
        db.query(XPTransaction)
        .filter(XPTransaction.user_id == current_user.id)
        .order_by(XPTransaction.created_at.desc(), XPTransaction.id.desc())
        .limit(10)
        .all()
    )

    return GamificationOverviewOut(
        xp_points=xp_val,
        streak_days=profile.streak_days if profile else 0,
        longest_streak=profile.longest_streak if profile else 0,
        streak_active_today=streak_active_today,
        challenges_completed=len(completed_ids),
        badges=[
            BadgeOut(
                code=b.code,
                name=b.name,
                description=b.description,
                icon_name=b.icon_name,
                xp_bonus=b.xp_bonus,
                earned=b.id in earned_map,
                earned_at=earned_map.get(b.id),
            )
            for b in all_badges
        ],
        leaderboard=_build_leaderboard(db, current_user.id),
        challenges=[
            GamifiedChallengeOut(
                id=c.id,
                slug=c.slug,
                title=c.title,
                challenge_type=c.challenge_type,
                language=c.language,
                difficulty=c.difficulty,
                topic=c.topic,
                prompt=c.prompt,
                code_snippet=c.code_snippet,
                options=c.options,
                xp_reward=c.xp_reward,
                is_daily_featured=c.is_daily_featured,
                completed=c.id in completed_ids,
            )
            for c in challenges
        ],
        weekly_calendar=weekly_cal,
        level_info=level_info,
        xp_history=[
            {
                "id": tx.id,
                "source_type": tx.source_type,
                "description": tx.description,
                "amount": tx.amount,
                "created_at": tx.created_at.isoformat(),
            }
            for tx in xp_txs
        ],
        xp_rules=XP_EARNING_RULES,
        daily_games=get_daily_games_overview(db, current_user.id),
    )


@router.post("/daily-games/quick-test/start", response_model=TopicAssessmentSessionOut, status_code=status.HTTP_201_CREATED)
def start_daily_quick_game(
    payload: DailyQuickGameStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TopicAssessmentSessionOut:
    """Launch an Aptitude Speed Test (3 min, 5 Qs) or Weak-Topic Challenge (5 min, 5 Qs) strictly from QuestionBankItem."""
    if payload.game_type == "aptitude_speed":
        pool = (
            db.query(QuestionBankItem)
            .filter(QuestionBankItem.category == "Aptitude")
            .all()
        )
        cat = "Aptitude"
        topic_label = "Aptitude Speed Sprint"
        duration_minutes = 3
    else:
        weak_cat, weak_top, weak_label = _pick_weak_topic_target(db, current_user.id)
        if weak_cat and weak_top:
            pool = (
                db.query(QuestionBankItem)
                .filter(
                    QuestionBankItem.category == weak_cat,
                    QuestionBankItem.topic == weak_top,
                )
                .all()
            )
            cat = weak_cat
            topic_label = weak_top
        else:
            pool = db.query(QuestionBankItem).all()
            cat = "Mixed"
            topic_label = weak_label
        duration_minutes = 5

    if not pool:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No questions available for this daily game.",
        )

    chosen = random.sample(pool, min(5, len(pool)))
    attempt = TopicAssessmentAttempt(
        user_id=current_user.id,
        category=cat,
        topic=topic_label,
        assessment_type=payload.game_type,
        week_key="",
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


@router.get("/leaderboard", response_model=list[LeaderboardEntryOut])
def get_leaderboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[LeaderboardEntryOut]:
    return _build_leaderboard(db, current_user.id)


@router.post("/challenges/{slug}/submit", response_model=ChallengeSubmitResultOut)
async def submit_challenge(
    slug: str,
    payload: ChallengeSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChallengeSubmitResultOut:
    challenge = (
        db.query(GamifiedChallenge).filter(GamifiedChallenge.slug == slug).first()
    )
    if not challenge:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Challenge not found.",
        )

    already_completed = (
        db.query(ChallengeAttempt)
        .filter(
            ChallengeAttempt.user_id == current_user.id,
            ChallengeAttempt.challenge_id == challenge.id,
            ChallengeAttempt.is_correct.is_(True),
        )
        .count()
        > 0
    )

    test_results_out: list[TestCaseResultOut] = []
    submitted_val = ""

    if challenge.challenge_type in ("daily_coding", "debugging"):
        if not payload.source_code or not payload.source_code.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Source code is required for coding/debugging challenges.",
            )
        submitted_val = payload.source_code
        eval_summary = await evaluate_test_cases(
            challenge.language,
            payload.source_code,
            challenge.test_cases,
            include_hidden_io=False,
        )
        is_correct = eval_summary["is_accepted"]
        test_results_out = [TestCaseResultOut(**r) for r in eval_summary["results"]]
        if is_correct:
            feedback = f"All {eval_summary['total_tests']} test cases passed ({eval_summary['engine']})!"
        else:
            feedback = (
                eval_summary["error_message"]
                or f"Passed {eval_summary['passed_tests']}/{eval_summary['total_tests']} test cases."
            )
    else:
        if payload.selected_option_index is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Please select an answer option.",
            )
        submitted_val = str(payload.selected_option_index)
        is_correct = payload.selected_option_index == challenge.correct_option_index
        feedback = (
            "Exact match! Great analytical trace."
            if is_correct
            else "Not quite right — review the execution trace explanation below."
        )

    if not is_correct:
        log_mistake(
            db,
            current_user.id,
            challenge.topic,
            "Coding",
            f"{challenge.challenge_type.replace('_', ' ').title()} Error",
        )

    xp_earned = (
        challenge.xp_reward
        if (is_correct and not already_completed)
        else 0
    )

    db.add(
        ChallengeAttempt(
            user_id=current_user.id,
            challenge_id=challenge.id,
            submitted_answer=submitted_val,
            is_correct=is_correct,
            xp_earned=xp_earned,
            time_taken_seconds=payload.time_taken_seconds,
            feedback=feedback,
        )
    )
    db.flush()

    unlocked_badges = recompute_student_analytics(
        db,
        current_user.id,
        xp_earned=xp_earned,
        xp_source_type="daily_game",
        xp_ref_key=f"challenge:{challenge.id}" if is_correct else None,
        xp_description=f"Completed {challenge.challenge_type.replace('_', ' ').title()}: {challenge.title}",
        record_activity=bool(is_correct),
    )
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )

    return ChallengeSubmitResultOut(
        challenge_slug=challenge.slug,
        is_correct=is_correct,
        xp_earned=xp_earned,
        feedback=feedback,
        explanation=challenge.explanation,
        test_results=test_results_out,
        newly_unlocked_badges=unlocked_badges,
        current_xp=profile.xp_points if profile else xp_earned,
        streak_days=profile.streak_days if profile else 0,
    )
