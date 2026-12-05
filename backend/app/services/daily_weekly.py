"""Shared query helpers for Daily Learning Games (6 modes), Weekly Tests (Java/DSA/Aptitude), and Topic Strengths."""
from datetime import date, datetime
from sqlalchemy.orm import Session

from app.models.assessment import (
    QuestionBankItem,
    TopicAssessmentAttempt,
    TopicAssessmentItem,
)
from app.models.coding import CodingProblem, CodingSubmission
from app.models.dashboard import WeakTopic
from app.models.gamification import (
    ChallengeAttempt,
    GamifiedChallenge,
    XPTransaction,
)
from app.models.quiz import Quiz, QuizAttempt, QuizQuestionResponse

WEEKLY_TEST_SPECS = [
    {
        "category": "Java",
        "title": "Weekly Java Benchmark",
        "question_count": 15,
        "duration_minutes": 20,
        "xp_reward": 120,
        "description": "15 timed questions balanced across Java fundamentals, OOP, exceptions, and collections.",
    },
    {
        "category": "DSA",
        "title": "Weekly DSA Benchmark",
        "question_count": 15,
        "duration_minutes": 25,
        "xp_reward": 120,
        "description": "15 timed questions across arrays, strings, sorting, recursion, linked lists, and hashing.",
    },
    {
        "category": "Aptitude",
        "title": "Weekly Aptitude Benchmark",
        "question_count": 20,
        "duration_minutes": 25,
        "xp_reward": 120,
        "description": "20 timed questions across quantitative aptitude, logical reasoning, and verbal ability.",
    },
]


def get_current_week_key(target_date: date | None = None) -> tuple[str, str]:
    d = target_date or date.today()
    iso_year, iso_week, _ = d.isocalendar()
    return f"{iso_year}-W{iso_week:02d}", f"Week {iso_week} · {d.strftime('%b %Y')}"


def _to_local_date(dt: datetime | None) -> date | None:
    if dt is None:
        return None
    if dt.tzinfo is not None:
        return dt.astimezone().date()
    return dt.date()


def get_weekly_tests_overview(db: Session, user_id: int) -> dict:
    """Return current ISO week's Java, DSA, and Aptitude benchmark tests and student progress."""
    week_key, week_label = get_current_week_key()
    attempts = (
        db.query(TopicAssessmentAttempt)
        .filter(
            TopicAssessmentAttempt.user_id == user_id,
            TopicAssessmentAttempt.assessment_type == "weekly",
            TopicAssessmentAttempt.week_key == week_key,
            TopicAssessmentAttempt.status == "completed",
        )
        .order_by(TopicAssessmentAttempt.created_at.desc())
        .all()
    )
    claimed_refs = {
        row.reference_key
        for row in db.query(XPTransaction)
        .filter(
            XPTransaction.user_id == user_id,
            XPTransaction.reference_key.like(f"weekly:{week_key}:%"),
        )
        .all()
    }

    by_cat: dict[str, list[TopicAssessmentAttempt]] = {}
    for att in attempts:
        by_cat.setdefault(att.category, []).append(att)

    cards = []
    completed_tracks = 0
    for spec in WEEKLY_TEST_SPECS:
        cat = spec["category"]
        cat_attempts = by_cat.get(cat, [])
        done = len(cat_attempts) > 0
        if done:
            completed_tracks += 1
        cards.append(
            {
                "category": cat,
                "title": spec["title"],
                "question_count": spec["question_count"],
                "duration_minutes": spec["duration_minutes"],
                "xp_reward": spec["xp_reward"],
                "description": spec["description"],
                "completed": done,
                "attempts_count": len(cat_attempts),
                "best_score": max((a.score_percent for a in cat_attempts), default=None),
                "latest_score": cat_attempts[0].score_percent if cat_attempts else None,
                "latest_attempt_id": cat_attempts[0].id if cat_attempts else None,
                "xp_already_claimed": f"weekly:{week_key}:{cat}" in claimed_refs,
            }
        )

    return {
        "week_key": week_key,
        "week_label": week_label,
        "completed_count": completed_tracks,
        "total_count": len(WEEKLY_TEST_SPECS),
        "tests": cards,
    }


def _pick_weak_topic_target(db: Session, user_id: int) -> tuple[str | None, str | None, str]:
    """Find the student's lowest mastery topic that maps cleanly to QuestionBankItem."""
    weak_rows = (
        db.query(WeakTopic)
        .filter(WeakTopic.user_id == user_id)
        .order_by(WeakTopic.mastery_percent.asc())
        .all()
    )
    qb_topics = {
        (row[0], row[1])
        for row in db.query(QuestionBankItem.category, QuestionBankItem.topic).distinct().all()
    }
    for wt in weak_rows:
        # Topic stored as "Java: Methods & OOP" or plain "Arrays"
        if ": " in wt.topic:
            cat_part, top_part = wt.topic.split(": ", 1)
            if (cat_part, top_part) in qb_topics:
                return cat_part, top_part, wt.topic
        for cat, top in qb_topics:
            if top.lower() == wt.topic.lower() or wt.topic.lower() in top.lower():
                return cat, top, f"{cat}: {top}"
    return None, None, "Diagnostic Calibration (Multi-Topic)"


def get_daily_games_overview(db: Session, user_id: int) -> list[dict]:
    """Return today's 6 daily learning games with real completion status for the logged-in student."""
    today = date.today()
    today_str = today.isoformat()
    ordinal = today.toordinal()

    all_challenges = db.query(GamifiedChallenge).order_by(GamifiedChallenge.id.asc()).all()
    by_type: dict[str, list[GamifiedChallenge]] = {}
    for ch in all_challenges:
        by_type.setdefault(ch.challenge_type, []).append(ch)

    today_challenge_wins = set()
    correct_challenge_attempts = (
        db.query(ChallengeAttempt)
        .filter(
            ChallengeAttempt.user_id == user_id,
            ChallengeAttempt.is_correct.is_(True),
        )
        .all()
    )
    ever_completed_challenge_ids = {a.challenge_id for a in correct_challenge_attempts}
    for a in correct_challenge_attempts:
        if _to_local_date(a.created_at) == today:
            today_challenge_wins.add(a.challenge_id)

    today_quick_attempts = (
        db.query(TopicAssessmentAttempt)
        .filter(
            TopicAssessmentAttempt.user_id == user_id,
            TopicAssessmentAttempt.assessment_type.in_(["aptitude_speed", "weak_topic"]),
            TopicAssessmentAttempt.status == "completed",
        )
        .all()
    )
    quick_done_today = {
        a.assessment_type
        for a in today_quick_attempts
        if _to_local_date(a.completed_at or a.created_at) == today
    }

    weak_cat, weak_top, weak_label = _pick_weak_topic_target(db, user_id)

    def pick_daily(ch_type: str) -> GamifiedChallenge | None:
        pool = by_type.get(ch_type, [])
        if not pool:
            return None
        return pool[ordinal % len(pool)]

    daily_coding = pick_daily("daily_coding")
    debugging = pick_daily("debugging")
    find_output = pick_daily("find_output")
    identify_error = pick_daily("identify_error")

    games = []

    if daily_coding:
        games.append(
            {
                "game_type": "daily_coding",
                "title": "Daily Coding Challenge",
                "subtitle": daily_coding.title,
                "description": f"Solve today's {daily_coding.language.upper()} algorithmic challenge ({daily_coding.difficulty}).",
                "xp_reward": daily_coding.xp_reward,
                "completed_today": (
                    daily_coding.id in today_challenge_wins
                    or daily_coding.id in ever_completed_challenge_ids
                ),
                "challenge_slug": daily_coding.slug,
                "target_topic": daily_coding.topic,
                "route_path": f"/challenges?type=daily_coding&slug={daily_coding.slug}",
            }
        )

    games.append(
        {
            "game_type": "aptitude_speed",
            "title": "Aptitude Speed Test",
            "subtitle": "5-Question 3-Minute Sprint",
            "description": "Rapid-fire Quantitative, Logical & Verbal accuracy sprint against a 180s timer.",
            "xp_reward": 50,
            "completed_today": "aptitude_speed" in quick_done_today,
            "challenge_slug": None,
            "target_topic": "Aptitude Mix",
            "route_path": "/challenges?quick=aptitude_speed",
        }
    )

    if debugging:
        games.append(
            {
                "game_type": "debugging",
                "title": "Debugging Challenge",
                "subtitle": debugging.title,
                "description": f"Patch the subtle bug in this {debugging.language.upper()} program and pass all test cases.",
                "xp_reward": debugging.xp_reward,
                "completed_today": (
                    debugging.id in today_challenge_wins
                    or debugging.id in ever_completed_challenge_ids
                ),
                "challenge_slug": debugging.slug,
                "target_topic": debugging.topic,
                "route_path": f"/challenges?type=debugging&slug={debugging.slug}",
            }
        )

    if find_output:
        games.append(
            {
                "game_type": "find_output",
                "title": "Predict the Code Output",
                "subtitle": find_output.title,
                "description": "Trace variables, recursion, or edge-case behavior and predict the exact output.",
                "xp_reward": find_output.xp_reward,
                "completed_today": (
                    find_output.id in today_challenge_wins
                    or find_output.id in ever_completed_challenge_ids
                ),
                "challenge_slug": find_output.slug,
                "target_topic": find_output.topic,
                "route_path": f"/challenges?type=find_output&slug={find_output.slug}",
            }
        )

    if identify_error:
        games.append(
            {
                "game_type": "identify_error",
                "title": "Find the Error",
                "subtitle": identify_error.title,
                "description": "Spot the exact logical flaw, compilation bug, or runtime trap in the snippet.",
                "xp_reward": identify_error.xp_reward,
            "completed_today": (
                    identify_error.id in today_challenge_wins
                    or identify_error.id in ever_completed_challenge_ids
                ),
                "challenge_slug": identify_error.slug,
                "target_topic": identify_error.topic,
                "route_path": f"/challenges?type=identify_error&slug={identify_error.slug}",
            }
        )

    games.append(
        {
            "game_type": "weak_topic",
            "title": "Weak-Topic Challenge",
            "subtitle": weak_label,
            "description": (
                f"Targeted 5-question drill focused on {weak_label}."
                if weak_top
                else "Calibrate your baseline across Java, DSA & Aptitude to surface weak topics."
            ),
            "xp_reward": 60,
            "completed_today": "weak_topic" in quick_done_today,
            "challenge_slug": None,
            "target_topic": f"{weak_cat}:{weak_top}" if weak_cat and weak_top else "Diagnostic",
            "route_path": "/challenges?quick=weak_topic",
        }
    )

    return games


def get_strong_topics(db: Session, user_id: int) -> list[dict]:
    """Compute topics where the student has achieved >= 75% accuracy strictly from DB attempts."""
    buckets: dict[str, dict] = {}

    subs = (
        db.query(CodingSubmission, CodingProblem)
        .join(CodingProblem, CodingSubmission.problem_id == CodingProblem.id)
        .filter(CodingSubmission.user_id == user_id)
        .all()
    )
    for sub, prob in subs:
        b = buckets.setdefault(prob.topic, {"domain": "Coding", "scores": [], "route": "/coding"})
        b["scores"].append(sub.accuracy_percent)

    q_resps = (
        db.query(QuizQuestionResponse)
        .join(QuizAttempt, QuizQuestionResponse.attempt_id == QuizAttempt.id)
        .filter(QuizAttempt.user_id == user_id)
        .all()
    )
    for r in q_resps:
        if not r.question:
            continue
        quiz = db.query(Quiz).filter(Quiz.id == r.question.quiz_id).first()
        domain = "Aptitude" if (quiz and quiz.category == "aptitude") else "CS Core"
        b = buckets.setdefault(r.question.topic, {"domain": domain, "scores": [], "route": "/quizzes"})
        b["scores"].append(100.0 if r.is_correct else 0.0)

    assess_items = (
        db.query(TopicAssessmentItem)
        .join(TopicAssessmentAttempt, TopicAssessmentItem.attempt_id == TopicAssessmentAttempt.id)
        .join(QuestionBankItem, TopicAssessmentItem.question_id == QuestionBankItem.id)
        .filter(
            TopicAssessmentAttempt.user_id == user_id,
            TopicAssessmentAttempt.status == "completed",
            TopicAssessmentItem.is_correct.is_not(None),
        )
        .all()
    )
    for it in assess_items:
        qb = it.question
        b = buckets.setdefault(
            f"{qb.category}: {qb.topic}",
            {"domain": qb.category, "scores": [], "route": "/quizzes"},
        )
        b["scores"].append(100.0 if it.is_correct else 0.0)

    strong = []
    for topic_name, info in buckets.items():
        avg = round(sum(info["scores"]) / len(info["scores"]), 1)
        if avg >= 75.0:
            strong.append(
                {
                    "topic": topic_name,
                    "domain": info["domain"],
                    "accuracy_percent": avg,
                    "attempts_count": len(info["scores"]),
                    "route_path": info["route"],
                }
            )
    strong.sort(key=lambda item: (-item["accuracy_percent"], -item["attempts_count"]))
    return strong[:5]
