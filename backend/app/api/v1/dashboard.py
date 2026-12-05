from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.assessment import (
    QuestionBankItem,
    TopicAssessmentAttempt,
    TopicAssessmentItem,
)
from app.models.coding import CodingProblem, CodingSubmission
from app.models.dashboard import (
    DailyTask,
    LearningModule,
    PerformancePoint,
    RecommendedActivity,
    WeakTopic,
)
from app.models.gamification import Badge, UserBadge, XPTransaction
from app.models.quiz import Quiz, QuizAttempt, QuizQuestionResponse
from app.models.user import StudentProfile, User
from app.schemas.dashboard import (
    AptitudePerformanceSummary,
    CodingPerformanceSummary,
    DailyGameCardOut,
    DailyTaskOut,
    DashboardBadgeOut,
    DashboardSummaryResponse,
    LearningModuleOut,
    LevelTierOut,
    PerformancePointOut,
    ReadinessBreakdown,
    RecommendedActivityOut,
    StreakSummaryOut,
    TopicStrengthOut,
    WeakTopicOut,
    WeeklyCalendarDayOut,
    WeeklyTestCardOut,
    WeeklyTestProgressOut,
    XPRuleOut,
    XPSummaryOut,
    XPTransactionOut,
)
from app.services.daily_weekly import (
    get_daily_games_overview,
    get_strong_topics,
    get_weekly_tests_overview,
)
from app.services.onboarding import compute_readiness_band, seed_student_workspace
from app.services.personalization import (
    LEVEL_TIERS,
    XP_EARNING_RULES,
    compute_level_info,
    get_weekly_calendar,
    recompute_streaks_from_logs,
    sync_profile_xp_from_ledger,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def _compute_real_aptitude_subscores(
    db: Session, user_id: int
) -> tuple[float, float, float]:
    """Compute Quantitative, Logical, and Verbal accuracy strictly from database answers."""
    buckets: dict[str, list[float]] = {
        "quant": [],
        "logical": [],
        "verbal": [],
    }

    q_responses = (
        db.query(QuizQuestionResponse)
        .join(QuizAttempt, QuizQuestionResponse.attempt_id == QuizAttempt.id)
        .filter(QuizAttempt.user_id == user_id)
        .all()
    )
    for resp in q_responses:
        if not resp.question:
            continue
        quiz = db.query(Quiz).filter(Quiz.id == resp.question.quiz_id).first()
        if not quiz or quiz.category != "aptitude":
            continue
        topic_lower = resp.question.topic.lower()
        val = 100.0 if resp.is_correct else 0.0
        if "logical" in topic_lower or "reasoning" in topic_lower:
            buckets["logical"].append(val)
        elif "verbal" in topic_lower or "grammar" in topic_lower:
            buckets["verbal"].append(val)
        else:
            buckets["quant"].append(val)

    assess_items = (
        db.query(TopicAssessmentItem)
        .join(
            TopicAssessmentAttempt,
            TopicAssessmentItem.attempt_id == TopicAssessmentAttempt.id,
        )
        .join(QuestionBankItem, TopicAssessmentItem.question_id == QuestionBankItem.id)
        .filter(
            TopicAssessmentAttempt.user_id == user_id,
            TopicAssessmentAttempt.status == "completed",
            QuestionBankItem.category == "Aptitude",
            TopicAssessmentItem.is_correct.is_not(None),
        )
        .all()
    )
    for item in assess_items:
        topic_lower = item.question.topic.lower()
        val = 100.0 if item.is_correct else 0.0
        if "logical" in topic_lower:
            buckets["logical"].append(val)
        elif "verbal" in topic_lower:
            buckets["verbal"].append(val)
        else:
            buckets["quant"].append(val)

    def avg_or_zero(vals: list[float]) -> float:
        return round(sum(vals) / len(vals), 1) if vals else 0.0

    return (
        avg_or_zero(buckets["quant"]),
        avg_or_zero(buckets["logical"]),
        avg_or_zero(buckets["verbal"]),
    )


def _compute_real_coding_breakdown(db: Session, user_id: int) -> dict:
    """
    Strictly compute unique solved, attempted, and failed coding problem counts
    directly from CodingSubmission joined to CodingProblem for this student only.
    """
    rows = (
        db.query(CodingSubmission, CodingProblem)
        .join(CodingProblem, CodingSubmission.problem_id == CodingProblem.id)
        .filter(CodingSubmission.user_id == user_id)
        .all()
    )
    total_problems_available = db.query(CodingProblem).count()
    if not rows:
        return {
            "easy_solved": 0,
            "medium_solved": 0,
            "hard_solved": 0,
            "total_solved": 0,
            "attempted_count": 0,
            "failed_count": 0,
            "total_submissions": 0,
            "total_problems_available": total_problems_available,
        }

    solved_by_id: dict[int, CodingProblem] = {}
    attempted_ids: set[int] = set()
    for sub, prob in rows:
        attempted_ids.add(prob.id)
        if sub.is_accepted:
            solved_by_id[prob.id] = prob

    failed_ids = attempted_ids - set(solved_by_id.keys())
    easy_solved = sum(1 for p in solved_by_id.values() if p.difficulty == "beginner")
    medium_solved = sum(1 for p in solved_by_id.values() if p.difficulty == "intermediate")
    hard_solved = sum(1 for p in solved_by_id.values() if p.difficulty == "advanced")

    return {
        "easy_solved": easy_solved,
        "medium_solved": medium_solved,
        "hard_solved": hard_solved,
        "total_solved": len(solved_by_id),
        "attempted_count": len(attempted_ids),
        "failed_count": len(failed_ids),
        "total_submissions": len(rows),
        "total_problems_available": total_problems_available,
    }


@router.get("", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummaryResponse:
    """Aggregate readiness, unique coding stats, XP/level, streaks, daily games, weekly tests, and analytics strictly from DB."""
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )
    if not profile:
        profile = seed_student_workspace(db, current_user)
        db.commit()
        db.refresh(profile)

    # Always synchronize non-demo user's live coding counts, streaks, and XP from source tables
    coding_counts = _compute_real_coding_breakdown(db, current_user.id)
    if not current_user.is_demo:
        changed = False
        if (
            profile.coding_easy_solved != coding_counts["easy_solved"]
            or profile.coding_medium_solved != coding_counts["medium_solved"]
            or profile.coding_hard_solved != coding_counts["hard_solved"]
        ):
            profile.coding_easy_solved = coding_counts["easy_solved"]
            profile.coding_medium_solved = coding_counts["medium_solved"]
            profile.coding_hard_solved = coding_counts["hard_solved"]
            changed = True
        recompute_streaks_from_logs(db, profile)
        sync_profile_xp_from_ledger(db, profile)
        if changed or db.dirty:
            db.commit()
            db.refresh(profile)

    tasks = (
        db.query(DailyTask)
        .filter(DailyTask.user_id == current_user.id)
        .order_by(DailyTask.is_completed.asc(), DailyTask.id.asc())
        .all()
    )
    modules = (
        db.query(LearningModule)
        .filter(LearningModule.user_id == current_user.id)
        .order_by(LearningModule.id.asc())
        .all()
    )
    weak_topics = (
        db.query(WeakTopic)
        .filter(WeakTopic.user_id == current_user.id)
        .order_by(WeakTopic.mastery_percent.asc())
        .all()
    )
    strong_topics = get_strong_topics(db, current_user.id)
    activities = (
        db.query(RecommendedActivity)
        .filter(RecommendedActivity.user_id == current_user.id)
        .order_by(RecommendedActivity.priority_rank.asc())
        .all()
    )
    trend = (
        db.query(PerformancePoint)
        .filter(PerformancePoint.user_id == current_user.id)
        .order_by(PerformancePoint.order_index.asc())
        .all()
    )

    quant_pct, logical_pct, verbal_pct = _compute_real_aptitude_subscores(
        db, current_user.id
    )

    xp_history = (
        db.query(XPTransaction)
        .filter(XPTransaction.user_id == current_user.id)
        .order_by(XPTransaction.created_at.desc(), XPTransaction.id.desc())
        .limit(10)
        .all()
    )
    level_info = compute_level_info(profile.xp_points)

    weekly_calendar = get_weekly_calendar(db, current_user.id)
    today_str = date.today().isoformat()
    streak_active_today = any(
        d["date"] == today_str and d["completed"] for d in weekly_calendar
    )

    todays_challenges = get_daily_games_overview(db, current_user.id)
    weekly_tests = get_weekly_tests_overview(db, current_user.id)

    all_badges = db.query(Badge).order_by(Badge.id.asc()).all()
    earned_map = {
        ub.badge_id: ub.earned_at
        for ub in db.query(UserBadge).filter(UserBadge.user_id == current_user.id).all()
    }

    return DashboardSummaryResponse(
        student_name=current_user.full_name,
        readiness=ReadinessBreakdown(
            overall_score=round(profile.overall_readiness_score, 1),
            coding_score=round(profile.coding_score, 1),
            aptitude_score=round(profile.aptitude_score, 1),
            interview_score=round(profile.interview_score, 1),
            resume_score=round(profile.resume_score, 1),
            streak_days=profile.streak_days,
            target_role=profile.target_role,
            readiness_band=compute_readiness_band(profile.overall_readiness_score),
        ),
        coding_performance=CodingPerformanceSummary(
            score=round(profile.coding_score, 1),
            easy_solved=coding_counts["easy_solved"],
            medium_solved=coding_counts["medium_solved"],
            hard_solved=coding_counts["hard_solved"],
            total_solved=coding_counts["total_solved"],
            attempted_count=coding_counts["attempted_count"],
            failed_count=coding_counts["failed_count"],
            total_submissions=coding_counts["total_submissions"],
            total_problems_available=coding_counts["total_problems_available"],
            preferred_language=profile.preferred_language,
        ),
        aptitude_performance=AptitudePerformanceSummary(
            score=round(profile.aptitude_score, 1),
            accuracy=round(profile.aptitude_accuracy, 1),
            tests_taken=profile.aptitude_tests_taken,
            quant_percent=quant_pct,
            logical_percent=logical_pct,
            verbal_percent=verbal_pct,
        ),
        daily_tasks=[DailyTaskOut.model_validate(item) for item in tasks],
        learning_progress=[LearningModuleOut.model_validate(item) for item in modules],
        weak_topics=[WeakTopicOut.model_validate(item) for item in weak_topics],
        strong_topics=[TopicStrengthOut(**item) for item in strong_topics],
        recommended_activities=[RecommendedActivityOut.model_validate(item) for item in activities],
        performance_trend=[PerformancePointOut.model_validate(item) for item in trend],
        xp_summary=XPSummaryOut(
            xp_points=profile.xp_points,
            **level_info,
            recent_history=[XPTransactionOut.model_validate(tx) for tx in xp_history],
            how_to_earn=[XPRuleOut(**r) for r in XP_EARNING_RULES],
            levels=[LevelTierOut(**t) for t in LEVEL_TIERS],
        ),
        streak_summary=StreakSummaryOut(
            current_streak=profile.streak_days,
            longest_streak=profile.longest_streak,
            streak_active_today=streak_active_today,
            weekly_calendar=[WeeklyCalendarDayOut(**d) for d in weekly_calendar],
        ),
        todays_challenges=[DailyGameCardOut(**g) for g in todays_challenges],
        weekly_tests=WeeklyTestProgressOut(
            week_key=weekly_tests["week_key"],
            week_label=weekly_tests["week_label"],
            completed_count=weekly_tests["completed_count"],
            total_count=weekly_tests["total_count"],
            tests=[WeeklyTestCardOut(**t) for t in weekly_tests["tests"]],
        ),
        badges=[
            DashboardBadgeOut(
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
    )
