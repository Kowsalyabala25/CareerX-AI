from datetime import date, datetime, timedelta, timezone
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.ai import InterviewSession
from app.models.analytics import TopicMistakeLog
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
from app.models.gamification import (
    Badge,
    ChallengeAttempt,
    DailyActivityLog,
    GamifiedChallenge,
    UserBadge,
    XPTransaction,
)
from app.models.quiz import Quiz, QuizAttempt, QuizQuestionResponse
from app.models.resume import ATSAnalysisReport
from app.models.user import StudentProfile, User

LEVEL_TIERS = [
    {"level": 1, "name": "Beginner", "min_xp": 0, "max_xp": 249},
    {"level": 2, "name": "Learner", "min_xp": 250, "max_xp": 599},
    {"level": 3, "name": "Problem Solver", "min_xp": 600, "max_xp": 1199},
    {"level": 4, "name": "Skilled Coder", "min_xp": 1200, "max_xp": 2199},
    {"level": 5, "name": "Placement Ready", "min_xp": 2200, "max_xp": None},
]

XP_EARNING_RULES = [
    {"activity": "Solve a unique DSA coding problem", "xp": "+35 to +95 XP", "rule": "Awarded once per unique problem solved"},
    {"activity": "Complete Weekly Java / DSA / Aptitude Test", "xp": "+30 to +120 XP", "rule": "Based on accuracy, once per week per track"},
    {"activity": "Complete Topic-Wise Assessment", "xp": "+10 to +120 XP", "rule": "First completion per topic per day"},
    {"activity": "Win Daily Learning Games", "xp": "+45 to +75 XP", "rule": "Once per unique challenge or daily game per day"},
    {"activity": "Complete AI Mock Interview / ATS Scan", "xp": "+90 XP / +25 XP", "rule": "Once per completed session or report"},
    {"activity": "Unlock Achievement Badges", "xp": "+50 to +100 XP", "rule": "One-time milestone bonus"},
]

LEGACY_SEED_TASK_TITLES = {
    "Solve 2 Sliding Window & Two-Pointer problems",
    "Complete Quantitative Aptitude timed sprint (15 Qs)",
    "Quantify impact metrics in top 2 resume projects",
    "Review Dynamic Programming state transitions with AI Mentor",
}


def compute_level_info(xp_points: int) -> dict:
    """Map actual XP total into the 5 CareerX levels."""
    xp = max(0, int(xp_points or 0))
    current = LEVEL_TIERS[0]
    next_tier = None
    for idx, tier in enumerate(LEVEL_TIERS):
        if xp >= tier["min_xp"]:
            current = tier
            next_tier = LEVEL_TIERS[idx + 1] if idx + 1 < len(LEVEL_TIERS) else None

    if next_tier:
        span = max(1, next_tier["min_xp"] - current["min_xp"])
        earned_in_tier = xp - current["min_xp"]
        pct = round(min(100.0, (earned_in_tier / span) * 100.0), 1)
        to_next = max(0, next_tier["min_xp"] - xp)
        next_name = next_tier["name"]
        next_threshold = next_tier["min_xp"]
    else:
        pct = 100.0
        to_next = 0
        next_name = None
        next_threshold = None

    return {
        "level_number": current["level"],
        "level_name": current["name"],
        "current_xp": xp,
        "next_level_name": next_name,
        "xp_for_current_level": current["min_xp"],
        "xp_for_next_level": next_threshold,
        "xp_to_next_level": to_next,
        "progress_percent": pct,
    }


def _to_date_str(dt: datetime | None) -> str:
    if dt is None:
        return date.today().isoformat()
    if dt.tzinfo is not None:
        return dt.astimezone().date().isoformat()
    return dt.date().isoformat()


def record_daily_activity(
    db: Session,
    user_id: int,
    activity_date: str | None = None,
    xp_added: int = 0,
    increment_count: int = 1,
) -> None:
    """Persist an eligible learning activity for a real calendar day."""
    d_str = activity_date or date.today().isoformat()
    row = (
        db.query(DailyActivityLog)
        .filter(
            DailyActivityLog.user_id == user_id,
            DailyActivityLog.activity_date == d_str,
        )
        .first()
    )
    if row:
        row.activities_count += max(0, increment_count)
        row.xp_earned += max(0, xp_added)
    else:
        db.add(
            DailyActivityLog(
                user_id=user_id,
                activity_date=d_str,
                activities_count=max(1, increment_count),
                xp_earned=max(0, xp_added),
            )
        )
    db.flush()


def recompute_streaks_from_logs(db: Session, profile: StudentProfile) -> tuple[int, int, str]:
    """Deterministically calculate current_streak and longest_streak strictly from DailyActivityLog dates."""
    rows = (
        db.query(DailyActivityLog)
        .filter(
            DailyActivityLog.user_id == profile.user_id,
            DailyActivityLog.activities_count > 0,
        )
        .all()
    )
    parsed_dates = sorted({date.fromisoformat(r.activity_date) for r in rows})
    if not parsed_dates:
        profile.streak_days = 0
        profile.longest_streak = 0
        profile.last_active_date = ""
        db.flush()
        return 0, 0, ""

    # Longest streak across all logged dates
    longest = 1
    run = 1
    for i in range(1, len(parsed_dates)):
        if (parsed_dates[i] - parsed_dates[i - 1]).days == 1:
            run += 1
            if run > longest:
                longest = run
        else:
            run = 1

    date_set = set(parsed_dates)
    today = date.today()
    yesterday = today - timedelta(days=1)

    current = 0
    cursor = today if today in date_set else (yesterday if yesterday in date_set else None)
    while cursor is not None and cursor in date_set:
        current += 1
        cursor = cursor - timedelta(days=1)

    last_str = parsed_dates[-1].isoformat()
    profile.streak_days = current
    profile.longest_streak = max(longest, current)
    profile.last_active_date = last_str
    db.flush()
    return current, profile.longest_streak, last_str


def get_weekly_calendar(db: Session, user_id: int) -> list[dict]:
    """Return the 7-day rolling calendar ending today using real DailyActivityLog entries."""
    today = date.today()
    days = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
    day_strs = [d.isoformat() for d in days]
    logs = (
        db.query(DailyActivityLog)
        .filter(
            DailyActivityLog.user_id == user_id,
            DailyActivityLog.activity_date.in_(day_strs),
        )
        .all()
    )
    log_map = {row.activity_date: row for row in logs}
    out = []
    for d in days:
        ds = d.isoformat()
        row = log_map.get(ds)
        out.append(
            {
                "date": ds,
                "day_label": d.strftime("%a"),
                "completed": bool(row and row.activities_count > 0),
                "activities_count": row.activities_count if row else 0,
                "xp_earned": row.xp_earned if row else 0,
                "is_today": d == today,
            }
        )
    return out


def sync_profile_xp_from_ledger(db: Session, profile: StudentProfile) -> int:
    """Recompute StudentProfile.xp_points strictly as the sum of XPTransaction rows."""
    total = (
        db.query(func.coalesce(func.sum(XPTransaction.amount), 0))
        .filter(XPTransaction.user_id == profile.user_id)
        .scalar()
    )
    profile.xp_points = int(total or 0)
    db.flush()
    return profile.xp_points


def award_xp_once(
    db: Session,
    user_id: int,
    source_type: str,
    reference_key: str,
    description: str,
    amount: int,
    *,
    record_activity: bool = True,
    activity_date: str | None = None,
    created_at: datetime | None = None,
) -> int:
    """
    Atomically award XP once per unique (user_id, reference_key) pair.
    Prevents duplicate rewards across coding problems, daily games, weekly tests, and badges.
    Returns actual XP added (0 if already rewarded).
    """
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if not profile:
        return 0

    existing = (
        db.query(XPTransaction)
        .filter(
            XPTransaction.user_id == user_id,
            XPTransaction.reference_key == reference_key,
        )
        .first()
    )
    d_str = activity_date or _to_date_str(created_at)

    if existing:
        if record_activity:
            record_daily_activity(db, user_id, activity_date=d_str, xp_added=0)
            recompute_streaks_from_logs(db, profile)
        return 0

    clean_amount = max(0, int(amount))
    if clean_amount > 0:
        tx = XPTransaction(
            user_id=user_id,
            source_type=source_type,
            reference_key=reference_key,
            description=description[:255],
            amount=clean_amount,
        )
        if created_at is not None:
            tx.created_at = created_at
        db.add(tx)
        db.flush()

    if record_activity:
        record_daily_activity(db, user_id, activity_date=d_str, xp_added=clean_amount)
        recompute_streaks_from_logs(db, profile)

    sync_profile_xp_from_ledger(db, profile)
    return clean_amount


def award_eligible_badges(db: Session, user_id: int) -> list[str]:
    """Check and award earned achievement badges using deduplicated XP ledger grants."""
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if not profile:
        return []

    existing_badge_ids = {
        ub.badge_id
        for ub in db.query(UserBadge).filter(UserBadge.user_id == user_id).all()
    }
    badges_by_code = {b.code: b for b in db.query(Badge).all()}

    accepted_subs = (
        db.query(CodingSubmission)
        .filter(CodingSubmission.user_id == user_id, CodingSubmission.is_accepted.is_(True))
        .all()
    )
    unique_solved_ids = {s.problem_id for s in accepted_subs}
    accepted_langs = {s.language for s in accepted_subs}
    quiz_high = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == user_id, QuizAttempt.score_percent >= 80.0)
        .count()
    ) + (
        db.query(TopicAssessmentAttempt)
        .filter(
            TopicAssessmentAttempt.user_id == user_id,
            TopicAssessmentAttempt.status == "completed",
            TopicAssessmentAttempt.score_percent >= 80.0,
        )
        .count()
    )
    debug_wins = (
        db.query(ChallengeAttempt)
        .join(GamifiedChallenge, ChallengeAttempt.challenge_id == GamifiedChallenge.id)
        .filter(
            ChallengeAttempt.user_id == user_id,
            ChallengeAttempt.is_correct.is_(True),
            GamifiedChallenge.challenge_type.in_(["debugging", "identify_error"]),
        )
        .count()
    )
    output_wins = (
        db.query(ChallengeAttempt)
        .join(GamifiedChallenge, ChallengeAttempt.challenge_id == GamifiedChallenge.id)
        .filter(
            ChallengeAttempt.user_id == user_id,
            ChallengeAttempt.is_correct.is_(True),
            GamifiedChallenge.challenge_type == "find_output",
        )
        .count()
    )

    conditions = {
        "first_solve": len(unique_solved_ids) >= 1,
        "polyglot_coder": len(accepted_langs) >= 2,
        "quiz_ace": quiz_high >= 1,
        "bug_hunter": debug_wins >= 1,
        "output_oracle": output_wins >= 1,
        "streak_builder": max(profile.streak_days, profile.longest_streak) >= 5,
    }

    newly_unlocked: list[str] = []
    for code, met in conditions.items():
        badge = badges_by_code.get(code)
        if met and badge and badge.id not in existing_badge_ids:
            db.add(UserBadge(user_id=user_id, badge_id=badge.id))
            db.flush()
            award_xp_once(
                db,
                user_id,
                source_type="badge",
                reference_key=f"badge:{code}",
                description=f"Unlocked Badge: {badge.name}",
                amount=badge.xp_bonus,
                record_activity=False,
            )
            newly_unlocked.append(badge.name)
    db.flush()
    return newly_unlocked


def log_mistake(
    db: Session,
    user_id: int,
    topic: str,
    domain: str,
    mistake_pattern: str,
) -> None:
    """Increment or insert a repeated mistake pattern entry."""
    existing = (
        db.query(TopicMistakeLog)
        .filter(
            TopicMistakeLog.user_id == user_id,
            TopicMistakeLog.topic == topic,
            TopicMistakeLog.mistake_pattern == mistake_pattern,
        )
        .first()
    )
    if existing:
        existing.occurrence_count += 1
        existing.last_occurred_at = datetime.now(timezone.utc)
    else:
        db.add(
            TopicMistakeLog(
                user_id=user_id,
                topic=topic,
                domain=domain,
                mistake_pattern=mistake_pattern,
                occurrence_count=1,
            )
        )
    db.flush()


def recompute_student_analytics(
    db: Session,
    user_id: int,
    *,
    xp_earned: int = 0,
    xp_source_type: str | None = None,
    xp_ref_key: str | None = None,
    xp_description: str | None = None,
    record_activity: bool = False,
    record_trend_point: bool = True,
) -> list[str]:
    """
    Recalculate student metrics strictly from real database records:
    - coding_easy/medium/hard_solved = unique solved problem counts by difficulty
    - coding_score = avg_submission_accuracy * 0.70 + min(30, unique_solved_problems * 2.0) (0 if no submissions)
    - aptitude_score = mean(completed QuizAttempt + TopicAssessmentAttempt scores) (0 if none)
    - interview_score = mean(completed InterviewSession overall_score) (0 if none)
    - resume_score = latest ATSAnalysisReport.estimated_score (0 if none)
    - overall_readiness_score = coding*0.35 + aptitude*0.25 + interview*0.20 + resume*0.20
    """
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    if not profile:
        return []

    profile.previous_readiness_score = profile.overall_readiness_score
    profile.previous_coding_score = profile.coding_score
    profile.previous_aptitude_score = profile.aptitude_score

    if xp_ref_key:
        award_xp_once(
            db,
            user_id,
            source_type=xp_source_type or "activity",
            reference_key=xp_ref_key,
            description=xp_description or "Completed learning activity",
            amount=xp_earned,
            record_activity=record_activity,
        )
    elif xp_earned > 0 or record_activity:
        if xp_earned > 0:
            award_xp_once(
                db,
                user_id,
                source_type=xp_source_type or "activity",
                reference_key=f"auto:{xp_source_type or 'act'}:{datetime.now(timezone.utc).timestamp()}",
                description=xp_description or "Completed learning activity",
                amount=xp_earned,
                record_activity=True,
            )
        elif record_activity:
            record_daily_activity(db, user_id)
            recompute_streaks_from_logs(db, profile)

    # 1. Real Coding Submissions (STRICTLY unique solved problems)
    submissions = (
        db.query(CodingSubmission)
        .filter(CodingSubmission.user_id == user_id)
        .all()
    )
    solved_problem_ids: set[int] = set()
    if submissions:
        avg_accuracy = sum(s.accuracy_percent for s in submissions) / len(submissions)
        solved_problem_ids = {s.problem_id for s in submissions if s.is_accepted}
        solved_problems = (
            db.query(CodingProblem)
            .filter(CodingProblem.id.in_(solved_problem_ids))
            .all()
            if solved_problem_ids
            else []
        )
        profile.coding_easy_solved = sum(1 for p in solved_problems if p.difficulty == "beginner")
        profile.coding_medium_solved = sum(1 for p in solved_problems if p.difficulty == "intermediate")
        profile.coding_hard_solved = sum(1 for p in solved_problems if p.difficulty == "advanced")
        solve_bonus = min(30.0, len(solved_problem_ids) * 2.0)
        profile.coding_score = round(min(100.0, avg_accuracy * 0.70 + solve_bonus), 1)
    else:
        profile.coding_easy_solved = 0
        profile.coding_medium_solved = 0
        profile.coding_hard_solved = 0
        profile.coding_score = 0.0

    # 2. Real Quizzes & Topic/Weekly Assessments
    quiz_attempts = db.query(QuizAttempt).filter(QuizAttempt.user_id == user_id).all()
    topic_attempts = (
        db.query(TopicAssessmentAttempt)
        .filter(
            TopicAssessmentAttempt.user_id == user_id,
            TopicAssessmentAttempt.status == "completed",
        )
        .all()
    )
    all_assessment_scores = [a.score_percent for a in quiz_attempts] + [
        a.score_percent for a in topic_attempts
    ]
    if all_assessment_scores:
        avg_assess = round(sum(all_assessment_scores) / len(all_assessment_scores), 1)
        profile.aptitude_accuracy = avg_assess
        profile.aptitude_tests_taken = len(all_assessment_scores)
        profile.aptitude_score = avg_assess
    else:
        profile.aptitude_accuracy = 0.0
        profile.aptitude_tests_taken = 0
        profile.aptitude_score = 0.0

    # 3. Real Completed Mock Interviews
    completed_interviews = (
        db.query(InterviewSession)
        .filter(
            InterviewSession.user_id == user_id,
            InterviewSession.status == "completed",
            InterviewSession.overall_score.is_not(None),
        )
        .all()
    )
    if completed_interviews:
        profile.interview_score = round(
            sum(iv.overall_score or 0.0 for iv in completed_interviews)
            / len(completed_interviews),
            1,
        )
    else:
        profile.interview_score = 0.0

    # 4. Real Latest ATS Resume Compatibility Score
    latest_ats = (
        db.query(ATSAnalysisReport)
        .filter(ATSAnalysisReport.user_id == user_id)
        .order_by(ATSAnalysisReport.created_at.desc())
        .first()
    )
    profile.resume_score = round(latest_ats.estimated_score, 1) if latest_ats else 0.0

    # 5. Documented Composite Placement Readiness Formula
    profile.overall_readiness_score = round(
        min(
            100.0,
            profile.coding_score * 0.35
            + profile.aptitude_score * 0.25
            + profile.interview_score * 0.20
            + profile.resume_score * 0.20,
        ),
        1,
    )

    # 6. Update LearningModule tracks strictly from completed DB items
    total_dsa_problems = max(1, db.query(CodingProblem).count())
    java_topics_done = len(
        {a.topic for a in topic_attempts if a.category == "Java" and a.score_percent >= 60.0}
    )
    aptitude_topics_done = len(
        {a.topic for a in topic_attempts if a.category == "Aptitude" and a.score_percent >= 60.0}
    )
    modules = db.query(LearningModule).filter(LearningModule.user_id == user_id).all()
    for mod in modules:
        if mod.domain == "DSA":
            mod.total_units = total_dsa_problems
            mod.completed_units = len(solved_problem_ids)
        elif mod.domain == "Java":
            mod.total_units = 5
            mod.completed_units = min(5, java_topics_done)
        elif mod.domain == "Aptitude":
            mod.total_units = 3
            mod.completed_units = min(3, aptitude_topics_done)
        elif mod.domain == "Interviews":
            mod.total_units = 4
            mod.completed_units = min(4, len(completed_interviews) + (1 if latest_ats else 0))

        mod.progress_percent = (
            round((mod.completed_units / mod.total_units) * 100.0, 1)
            if mod.total_units > 0
            else 0.0
        )
        mod.status = (
            "completed"
            if mod.progress_percent >= 100.0
            else ("in_progress" if mod.completed_units > 0 else "not_started")
        )

    # 7. Recompute Topic Performance & Weak Topics strictly from real attempts
    topic_scores: dict[str, dict] = {}

    for sub in submissions:
        prob = db.query(CodingProblem).filter(CodingProblem.id == sub.problem_id).first()
        if not prob:
            continue
        entry = topic_scores.setdefault(
            prob.topic,
            {"domain": "Coding", "scores": [], "route": "/coding"},
        )
        entry["scores"].append(sub.accuracy_percent)

    q_responses = (
        db.query(QuizQuestionResponse)
        .join(QuizAttempt, QuizQuestionResponse.attempt_id == QuizAttempt.id)
        .filter(QuizAttempt.user_id == user_id)
        .all()
    )
    for resp in q_responses:
        q = resp.question
        if not q:
            continue
        quiz = db.query(Quiz).filter(Quiz.id == q.quiz_id).first()
        domain = "Aptitude" if (quiz and quiz.category == "aptitude") else "CS Core"
        entry = topic_scores.setdefault(
            q.topic,
            {"domain": domain, "scores": [], "route": "/quizzes"},
        )
        entry["scores"].append(100.0 if resp.is_correct else 0.0)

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
            TopicAssessmentItem.is_correct.is_not(None),
        )
        .all()
    )
    for item in assess_items:
        qb = item.question
        route = "/coding" if qb.category == "DSA" else "/quizzes"
        entry = topic_scores.setdefault(
            f"{qb.category}: {qb.topic}",
            {"domain": qb.category, "scores": [], "route": route},
        )
        entry["scores"].append(100.0 if item.is_correct else 0.0)

    db.query(WeakTopic).filter(WeakTopic.user_id == user_id).delete()
    if topic_scores:
        ranked = []
        for topic_name, info in topic_scores.items():
            avg_val = round(sum(info["scores"]) / len(info["scores"]), 1)
            ranked.append((avg_val, topic_name, info["domain"], info["route"]))
        ranked.sort(key=lambda item: item[0])

        for avg_val, topic_name, domain, route in ranked[:5]:
            if avg_val >= 85.0 and len(ranked) > 1:
                continue
            impact = "critical" if avg_val < 55 else ("moderate" if avg_val < 75 else "watch")
            action = (
                f"Practice targeted {topic_name} problems and review mistake logs"
                if domain in ("Coding", "DSA")
                else f"Take a timed {topic_name} assessment and review explanations"
            )
            db.add(
                WeakTopic(
                    user_id=user_id,
                    topic=topic_name,
                    domain=domain,
                    mastery_percent=avg_val,
                    accuracy_percent=avg_val,
                    impact_level=impact,
                    recommended_action=action,
                    route_path=route,
                )
            )

        weakest_avg, weakest_topic, weakest_domain, weakest_route = ranked[0]
        db.query(RecommendedActivity).filter(RecommendedActivity.user_id == user_id).delete()
        db.add_all(
            [
                RecommendedActivity(
                    user_id=user_id,
                    title=f"Improve {weakest_topic} ({weakest_avg}%)",
                    description=f"Your recorded accuracy in {weakest_topic} ({weakest_domain}) is {weakest_avg}%. Complete a focused drill now.",
                    category="Personalized Focus",
                    estimated_minutes=20,
                    xp_reward=60,
                    priority_rank=1,
                    route_path=weakest_route,
                ),
                RecommendedActivity(
                    user_id=user_id,
                    title="Attempt Weekly Java, DSA, or Aptitude Test",
                    description="Complete this week's 15-20 question timed placement benchmark.",
                    category="Weekly Assessment",
                    estimated_minutes=20,
                    xp_reward=100,
                    priority_rank=2,
                    route_path="/quizzes",
                ),
                RecommendedActivity(
                    user_id=user_id,
                    title="Play Today's 6 Daily Learning Games",
                    description="Keep your streak alive with coding, speed aptitude, debug, and weak-topic drills.",
                    category="Daily Games",
                    estimated_minutes=15,
                    xp_reward=60,
                    priority_rank=3,
                    route_path="/challenges",
                ),
            ]
        )

    # 8. Append real PerformancePoint snapshot (only when triggered by an actual activity)
    if record_trend_point:
        existing_count = (
            db.query(PerformancePoint)
            .filter(PerformancePoint.user_id == user_id)
            .count()
        )
        label = f"#{existing_count + 1}"
        db.add(
            PerformancePoint(
                user_id=user_id,
                label=label,
                coding_score=profile.coding_score,
                aptitude_score=profile.aptitude_score,
                readiness_score=profile.overall_readiness_score,
                problems_solved=len(solved_problem_ids),
                order_index=existing_count + 1,
            )
        )

    recompute_streaks_from_logs(db, profile)
    unlocked = award_eligible_badges(db, user_id)
    sync_profile_xp_from_ledger(db, profile)
    db.commit()
    return unlocked


def reconcile_legacy_fake_data(db: Session) -> None:
    """
    One-time/idempotent cleanup of stale pre-upgrade fake metrics (e.g. 24/13/3 coding counts,
    fake 120 baseline XP, fake 5-day streak, synthetic Wk 1..Wk 5 trend points, untouched seed tasks)
    across non-demo users, backfilling real XPTransaction and DailyActivityLog rows from DB history.
    """
    users = db.query(User).filter(User.is_demo.is_(False)).all()
    if not users:
        return

    badges_by_id = {b.id: b for b in db.query(Badge).all()}

    for user in users:
        profile = user.profile
        if not profile:
            continue

        # 1. Remove synthetic Wk 1..Wk 5 trend points
        db.query(PerformancePoint).filter(
            PerformancePoint.user_id == user.id,
            PerformancePoint.label.in_(["Wk 1", "Wk 2", "Wk 3", "Wk 4", "Wk 5"]),
        ).delete(synchronize_session=False)

        # Remove old un-interacted fake template tasks
        db.query(DailyTask).filter(
            DailyTask.user_id == user.id,
            DailyTask.title.in_(list(LEGACY_SEED_TASK_TITLES)),
        ).delete(synchronize_session=False)

        # 2. Check if real activity ledger needs backfilling
        has_tx = db.query(XPTransaction).filter(XPTransaction.user_id == user.id).count() > 0
        has_log = db.query(DailyActivityLog).filter(DailyActivityLog.user_id == user.id).count() > 0

        if not has_tx and not has_log:
            # Backfill Coding solves (unique problems only)
            accepted_subs = (
                db.query(CodingSubmission)
                .filter(CodingSubmission.user_id == user.id, CodingSubmission.is_accepted.is_(True))
                .order_by(CodingSubmission.created_at.asc())
                .all()
            )
            seen_probs: set[int] = set()
            for sub in accepted_subs:
                if sub.problem_id in seen_probs:
                    continue
                seen_probs.add(sub.problem_id)
                prob = db.query(CodingProblem).filter(CodingProblem.id == sub.problem_id).first()
                if prob:
                    award_xp_once(
                        db,
                        user.id,
                        source_type="coding",
                        reference_key=f"coding:{prob.id}",
                        description=f"Solved Coding Problem: {prob.title}",
                        amount=prob.xp_reward,
                        record_activity=True,
                        activity_date=_to_date_str(sub.created_at),
                        created_at=sub.created_at,
                    )

            # Backfill Quiz attempts (once per quiz)
            q_attempts = (
                db.query(QuizAttempt)
                .filter(QuizAttempt.user_id == user.id)
                .order_by(QuizAttempt.created_at.asc())
                .all()
            )
            for qa in q_attempts:
                award_xp_once(
                    db,
                    user.id,
                    source_type="quiz",
                    reference_key=f"quiz:{qa.quiz_id}",
                    description=f"Completed Quiz #{qa.quiz_id}",
                    amount=qa.xp_earned,
                    record_activity=True,
                    activity_date=_to_date_str(qa.created_at),
                    created_at=qa.created_at,
                )

            # Backfill Topic Assessments
            t_attempts = (
                db.query(TopicAssessmentAttempt)
                .filter(
                    TopicAssessmentAttempt.user_id == user.id,
                    TopicAssessmentAttempt.status == "completed",
                )
                .order_by(TopicAssessmentAttempt.created_at.asc())
                .all()
            )
            for ta in t_attempts:
                d_str = _to_date_str(ta.completed_at or ta.created_at)
                ref = (
                    f"weekly:{ta.week_key}:{ta.category}"
                    if ta.assessment_type == "weekly" and ta.week_key
                    else f"topic_assess:{ta.category}:{ta.topic}:{d_str}"
                )
                award_xp_once(
                    db,
                    user.id,
                    source_type="weekly_test" if ta.assessment_type == "weekly" else "assessment",
                    reference_key=ref,
                    description=f"Completed {ta.category}: {ta.topic}",
                    amount=ta.xp_earned,
                    record_activity=True,
                    activity_date=d_str,
                    created_at=ta.completed_at or ta.created_at,
                )

            # Backfill Challenge attempts
            c_attempts = (
                db.query(ChallengeAttempt)
                .filter(ChallengeAttempt.user_id == user.id, ChallengeAttempt.is_correct.is_(True))
                .order_by(ChallengeAttempt.created_at.asc())
                .all()
            )
            for ca in c_attempts:
                award_xp_once(
                    db,
                    user.id,
                    source_type="daily_game",
                    reference_key=f"challenge:{ca.challenge_id}",
                    description=f"Completed Challenge #{ca.challenge_id}",
                    amount=ca.xp_earned,
                    record_activity=True,
                    activity_date=_to_date_str(ca.created_at),
                    created_at=ca.created_at,
                )

            # Backfill Completed Interviews & ATS reports
            interviews = (
                db.query(InterviewSession)
                .filter(InterviewSession.user_id == user.id, InterviewSession.status == "completed")
                .all()
            )
            for iv in interviews:
                award_xp_once(
                    db,
                    user.id,
                    source_type="interview",
                    reference_key=f"interview:{iv.id}",
                    description=f"Completed {iv.interview_type} Mock Interview",
                    amount=90,
                    record_activity=True,
                    activity_date=_to_date_str(iv.created_at),
                    created_at=iv.created_at,
                )

            ats_reports = db.query(ATSAnalysisReport).filter(ATSAnalysisReport.user_id == user.id).all()
            for ats in ats_reports:
                award_xp_once(
                    db,
                    user.id,
                    source_type="ats",
                    reference_key=f"ats:{ats.id}",
                    description=f"ATS Resume Scan ({ats.filename})",
                    amount=25,
                    record_activity=True,
                    activity_date=_to_date_str(ats.created_at),
                    created_at=ats.created_at,
                )

            # Recompute true streaks and prune fake streak_builder badges if < 5 real days
            recompute_streaks_from_logs(db, profile)
            user_badges = db.query(UserBadge).filter(UserBadge.user_id == user.id).all()
            for ub in user_badges:
                badge = badges_by_id.get(ub.badge_id)
                if not badge:
                    continue
                if badge.code == "streak_builder" and profile.longest_streak < 5:
                    db.delete(ub)
                    db.flush()
                    continue
                award_xp_once(
                    db,
                    user.id,
                    source_type="badge",
                    reference_key=f"badge:{badge.code}",
                    description=f"Unlocked Badge: {badge.name}",
                    amount=badge.xp_bonus,
                    record_activity=False,
                    created_at=ub.earned_at,
                )

        # Reconcile all coding counts, streaks, XP, and composite scores cleanly
        recompute_student_analytics(db, user.id, record_trend_point=False)


def generate_daily_learning_plan(db: Session, user_id: int) -> list[DailyTask]:
    """Generate personalized DailyTask items from real weak topics, mistakes, and study goal."""
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
    weak_topics = (
        db.query(WeakTopic)
        .filter(WeakTopic.user_id == user_id)
        .order_by(WeakTopic.mastery_percent.asc())
        .limit(2)
        .all()
    )
    top_mistake = (
        db.query(TopicMistakeLog)
        .filter(TopicMistakeLog.user_id == user_id)
        .order_by(TopicMistakeLog.occurrence_count.desc())
        .first()
    )

    goal_mins = profile.daily_study_goal_minutes if profile else 90
    per_task = max(15, min(40, goal_mins // 3))

    existing_titles = {
        t.title
        for t in db.query(DailyTask)
        .filter(DailyTask.user_id == user_id, DailyTask.is_completed.is_(False))
        .all()
    }

    candidates = []
    for wt in weak_topics:
        route = "/coding" if wt.domain in ("Coding", "DSA") else "/quizzes"
        cat = "coding" if wt.domain in ("Coding", "DSA") else "aptitude"
        candidates.append(
            (
                f"Focused Drill: {wt.topic} (recorded {wt.mastery_percent}%)",
                cat,
                "high" if wt.mastery_percent < 60 else "medium",
                per_task,
                route,
            )
        )

    if top_mistake:
        candidates.append(
            (
                f"Fix Repeated Mistake: {top_mistake.mistake_pattern} in {top_mistake.topic}",
                "learning",
                "high",
                20,
                "/skills",
            )
        )
    elif not candidates:
        candidates.append(
            (
                "Complete 1 Topic-Wise Assessment (Java, DSA, or Aptitude)",
                "aptitude",
                "high",
                15,
                "/quizzes",
            )
        )
        candidates.append(
            (
                "Solve 1 Beginner DSA Coding Problem",
                "coding",
                "medium",
                25,
                "/coding",
            )
        )

    created: list[DailyTask] = []
    for title, cat, prio, mins, route in candidates:
        if title in existing_titles:
            continue
        task = DailyTask(
            user_id=user_id,
            title=title[:200],
            category=cat,
            priority=prio,
            estimated_minutes=mins,
            is_completed=False,
            route_path=route,
        )
        db.add(task)
        created.append(task)

    db.commit()
    for t in created:
        db.refresh(t)
    return created
