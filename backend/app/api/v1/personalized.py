from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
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
    WeakTopic,
)
from app.models.gamification import ChallengeAttempt, GamifiedChallenge
from app.models.quiz import Quiz, QuizAttempt, QuizQuestionResponse
from app.models.user import StudentProfile, User
from app.schemas.dashboard import DailyTaskOut
from app.schemas.stage2 import (
    MistakePatternOut,
    PerformanceDeltaOut,
    PersonalizedInsightsOut,
    RecommendedExerciseOut,
    TopicPerformanceItem,
)
from app.schemas.stage4 import (
    DailyActivitySummary,
    FullAnalyticsOut,
    InterviewScorePoint,
    QuizPerformanceBar,
)
from app.services.onboarding import compute_readiness_band
from app.services.personalization import generate_daily_learning_plan

router = APIRouter(prefix="/personalized", tags=["Personalized Learning"])


@router.get("/insights", response_model=PersonalizedInsightsOut)
def get_personalized_insights(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PersonalizedInsightsOut:
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )
    submissions = (
        db.query(CodingSubmission)
        .filter(CodingSubmission.user_id == current_user.id)
        .all()
    )
    quiz_attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == current_user.id)
        .all()
    )
    topic_attempts = (
        db.query(TopicAssessmentAttempt)
        .filter(
            TopicAssessmentAttempt.user_id == current_user.id,
            TopicAssessmentAttempt.status == "completed",
        )
        .all()
    )

    coding_acc_avg = (
        round(sum(s.accuracy_percent for s in submissions) / len(submissions), 1)
        if submissions
        else 0.0
    )
    coding_avg_time = (
        round(sum(s.time_taken_seconds for s in submissions) / len(submissions))
        if submissions
        else 0
    )
    all_quiz_scores = [a.score_percent for a in quiz_attempts] + [
        a.score_percent for a in topic_attempts
    ]
    quiz_acc_avg = (
        round(sum(all_quiz_scores) / len(all_quiz_scores), 1)
        if all_quiz_scores
        else 0.0
    )

    # Aggregate topic breakdown from actual coding + quiz responses
    topic_map: dict[str, dict] = {}
    for sub in submissions:
        if not sub.problem:
            continue
        entry = topic_map.setdefault(
            sub.problem.topic, {"domain": "Coding", "scores": []}
        )
        entry["scores"].append(sub.accuracy_percent)

    q_responses = (
        db.query(QuizQuestionResponse)
        .join(QuizAttempt, QuizQuestionResponse.attempt_id == QuizAttempt.id)
        .filter(QuizAttempt.user_id == current_user.id)
        .all()
    )
    for resp in q_responses:
        if not resp.question:
            continue
        quiz = db.query(Quiz).filter(Quiz.id == resp.question.quiz_id).first()
        domain = "Aptitude" if (quiz and quiz.category == "aptitude") else "CS Core"
        entry = topic_map.setdefault(
            resp.question.topic, {"domain": domain, "scores": []}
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
            TopicAssessmentAttempt.user_id == current_user.id,
            TopicAssessmentAttempt.status == "completed",
            TopicAssessmentItem.is_correct.is_not(None),
        )
        .all()
    )
    for item in assess_items:
        qb = item.question
        entry = topic_map.setdefault(
            f"{qb.category}: {qb.topic}", {"domain": qb.category, "scores": []}
        )
        entry["scores"].append(100.0 if item.is_correct else 0.0)

    topic_breakdown: list[TopicPerformanceItem] = []
    for topic_name, info in topic_map.items():
        avg_val = round(sum(info["scores"]) / len(info["scores"]), 1)
        status_label = (
            "strong" if avg_val >= 80 else ("improving" if avg_val >= 60 else "weak")
        )
        topic_breakdown.append(
            TopicPerformanceItem(
                topic=topic_name,
                domain=info["domain"],
                accuracy_percent=avg_val,
                attempts_count=len(info["scores"]),
                status=status_label,
            )
        )
    topic_breakdown.sort(key=lambda t: t.accuracy_percent)

    mistakes = (
        db.query(TopicMistakeLog)
        .filter(TopicMistakeLog.user_id == current_user.id)
        .order_by(TopicMistakeLog.occurrence_count.desc(), TopicMistakeLog.last_occurred_at.desc())
        .limit(8)
        .all()
    )

    # Match weak topics to real DB exercises (problems, quizzes, challenges)
    weak_topic_names = [t.topic for t in topic_breakdown if t.status != "strong"]
    recommended_exercises: list[RecommendedExerciseOut] = []

    solved_prob_ids = {s.problem_id for s in submissions if s.is_accepted}
    problems = db.query(CodingProblem).all()
    for prob in problems:
        if prob.id in solved_prob_ids:
            continue
        if not weak_topic_names or prob.topic in weak_topic_names:
            recommended_exercises.append(
                RecommendedExerciseOut(
                    title=prob.title,
                    exercise_type="coding",
                    topic=prob.topic,
                    difficulty=prob.difficulty,
                    reason=(
                        f"Targets weak area: {prob.topic}"
                        if prob.topic in weak_topic_names
                        else f"Build core fluency in {prob.topic}"
                    ),
                    route_path=f"/coding?problem={prob.slug}",
                    slug=prob.slug,
                )
            )
        if len(recommended_exercises) >= 3:
            break

    quizzes = db.query(Quiz).all()
    for quiz in quizzes[:2]:
        recommended_exercises.append(
            RecommendedExerciseOut(
                title=quiz.title,
                exercise_type="quiz",
                topic=quiz.topic,
                difficulty=quiz.difficulty,
                reason=f"Timed {quiz.category} accuracy reinforcement",
                route_path=f"/quizzes?quiz={quiz.slug}",
                slug=quiz.slug,
            )
        )

    challenge = db.query(GamifiedChallenge).first()
    if challenge:
        recommended_exercises.append(
            RecommendedExerciseOut(
                title=challenge.title,
                exercise_type="challenge",
                topic=challenge.topic,
                difficulty=challenge.difficulty,
                reason="Sharpen bug detection and earn bonus XP",
                route_path="/challenges",
                slug=challenge.slug,
            )
        )

    comparison: list[PerformanceDeltaOut] = []
    if profile:
        comparison = [
            PerformanceDeltaOut(
                metric="Overall Readiness",
                previous_value=round(profile.previous_readiness_score, 1),
                current_value=round(profile.overall_readiness_score, 1),
                delta=round(profile.overall_readiness_score - profile.previous_readiness_score, 1),
            ),
            PerformanceDeltaOut(
                metric="Coding Score",
                previous_value=round(profile.previous_coding_score, 1),
                current_value=round(profile.coding_score, 1),
                delta=round(profile.coding_score - profile.previous_coding_score, 1),
            ),
            PerformanceDeltaOut(
                metric="Aptitude Score",
                previous_value=round(profile.previous_aptitude_score, 1),
                current_value=round(profile.aptitude_score, 1),
                delta=round(profile.aptitude_score - profile.previous_aptitude_score, 1),
            ),
        ]

    return PersonalizedInsightsOut(
        coding_accuracy_avg=coding_acc_avg,
        coding_avg_time_seconds=coding_avg_time,
        quiz_accuracy_avg=quiz_acc_avg,
        total_coding_submissions=len(submissions),
        total_quiz_attempts=len(quiz_attempts) + len(topic_attempts),
        topic_breakdown=topic_breakdown,
        repeated_mistakes=[MistakePatternOut.model_validate(m) for m in mistakes],
        recommended_exercises=recommended_exercises,
        performance_comparison=comparison,
    )


@router.post("/generate-plan", response_model=list[DailyTaskOut])
def trigger_daily_plan_generation(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DailyTaskOut]:
    tasks = generate_daily_learning_plan(db, current_user.id)
    return [DailyTaskOut.model_validate(t) for t in tasks]


@router.get("/full-analytics", response_model=FullAnalyticsOut)
def get_full_performance_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FullAnalyticsOut:
    """Return comprehensive database-backed analytics across all 8 required placement pillars."""
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )
    submissions = (
        db.query(CodingSubmission)
        .filter(CodingSubmission.user_id == current_user.id)
        .all()
    )
    quiz_attempts = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == current_user.id)
        .all()
    )
    topic_attempts = (
        db.query(TopicAssessmentAttempt)
        .filter(
            TopicAssessmentAttempt.user_id == current_user.id,
            TopicAssessmentAttempt.status == "completed",
        )
        .order_by(TopicAssessmentAttempt.created_at.desc())
        .all()
    )
    q_responses = (
        db.query(QuizQuestionResponse)
        .join(QuizAttempt, QuizQuestionResponse.attempt_id == QuizAttempt.id)
        .filter(QuizAttempt.user_id == current_user.id)
        .all()
    )
    assess_items = (
        db.query(TopicAssessmentItem)
        .join(
            TopicAssessmentAttempt,
            TopicAssessmentItem.attempt_id == TopicAssessmentAttempt.id,
        )
        .join(QuestionBankItem, TopicAssessmentItem.question_id == QuestionBankItem.id)
        .filter(
            TopicAssessmentAttempt.user_id == current_user.id,
            TopicAssessmentAttempt.status == "completed",
            TopicAssessmentItem.is_correct.is_not(None),
        )
        .all()
    )
    weak_topics = (
        db.query(WeakTopic)
        .filter(WeakTopic.user_id == current_user.id)
        .order_by(WeakTopic.mastery_percent.asc())
        .all()
    )
    modules = (
        db.query(LearningModule)
        .filter(LearningModule.user_id == current_user.id)
        .order_by(LearningModule.id.asc())
        .all()
    )
    interviews = (
        db.query(InterviewSession)
        .filter(
            InterviewSession.user_id == current_user.id,
            InterviewSession.status == "completed",
        )
        .order_by(InterviewSession.created_at.asc())
        .all()
    )
    tasks = db.query(DailyTask).filter(DailyTask.user_id == current_user.id).all()
    challenge_wins = (
        db.query(ChallengeAttempt)
        .filter(
            ChallengeAttempt.user_id == current_user.id,
            ChallengeAttempt.is_correct.is_(True),
        )
        .count()
    )
    trend_points = (
        db.query(PerformancePoint)
        .filter(PerformancePoint.user_id == current_user.id)
        .order_by(PerformancePoint.order_index.asc())
        .all()
    )

    accepted_subs = [s for s in submissions if s.is_accepted]
    unique_solved = len({s.problem_id for s in accepted_subs})
    total_coding_problems = db.query(CodingProblem).count()
    coding_acc_avg = (
        round(sum(s.accuracy_percent for s in submissions) / len(submissions), 1)
        if submissions
        else 0.0
    )
    coding_avg_time = (
        round(sum(s.time_taken_seconds for s in submissions) / len(submissions))
        if submissions
        else 0
    )

    total_time_spent = (
        sum(s.time_taken_seconds for s in submissions)
        + sum(a.time_taken_seconds for a in quiz_attempts)
        + sum(a.time_taken_seconds for a in topic_attempts)
    )

    correct_mcq = sum(1 for r in q_responses if r.is_correct) + sum(
        1 for it in assess_items if it.is_correct
    )
    incorrect_mcq = sum(1 for r in q_responses if not r.is_correct) + sum(
        1 for it in assess_items if not it.is_correct
    )
    total_questions_attempted = len(q_responses) + len(assess_items) + len(submissions)
    total_correct = correct_mcq + len(accepted_subs)
    total_incorrect = incorrect_mcq + (len(submissions) - len(accepted_subs))

    # Topic-wise accuracy across all real coding + quiz + topic assessments
    topic_buckets: dict[str, dict] = {}
    for sub in submissions:
        if not sub.problem:
            continue
        b = topic_buckets.setdefault(
            sub.problem.topic, {"domain": "DSA Coding", "scores": []}
        )
        b["scores"].append(sub.accuracy_percent)
    for r in q_responses:
        if not r.question:
            continue
        b = topic_buckets.setdefault(r.question.topic, {"domain": "Quiz", "scores": []})
        b["scores"].append(100.0 if r.is_correct else 0.0)
    for it in assess_items:
        b = topic_buckets.setdefault(
            f"{it.question.category}: {it.question.topic}",
            {"domain": it.question.category, "scores": []},
        )
        b["scores"].append(100.0 if it.is_correct else 0.0)

    topic_wise_accuracy = []
    for t_name, info in topic_buckets.items():
        acc = round(sum(info["scores"]) / len(info["scores"]), 1)
        topic_wise_accuracy.append(
            {
                "topic": t_name,
                "domain": info["domain"],
                "accuracy_percent": acc,
                "attempts_count": len(info["scores"]),
                "status": "strong" if acc >= 75 else ("improving" if acc >= 55 else "weak"),
            }
        )
    topic_wise_accuracy.sort(key=lambda x: x["accuracy_percent"])
    strongest_topics = sorted(
        [t for t in topic_wise_accuracy if t["accuracy_percent"] >= 60],
        key=lambda x: -x["accuracy_percent"],
    )[:5]

    cat_map: dict[str, list[float]] = {}
    for att in quiz_attempts:
        cat = att.quiz.category if att.quiz else "general"
        cat_map.setdefault(cat, []).append(att.score_percent)
    for att in topic_attempts:
        cat_map.setdefault(att.category, []).append(att.score_percent)

    quiz_perf_bars = [
        QuizPerformanceBar(
            category=cat.title(),
            avg_score=round(sum(vals) / len(vals), 1),
            attempts=len(vals),
        )
        for cat, vals in cat_map.items()
    ]

    assessment_scores = [
        {
            "title": f"{att.category}: {att.topic}",
            "score_percent": att.score_percent,
            "correct_count": att.correct_count,
            "question_count": att.question_count,
            "time_taken_seconds": att.time_taken_seconds,
            "created_at": att.created_at.isoformat(),
        }
        for att in topic_attempts[:15]
    ] + [
        {
            "title": att.quiz.title if att.quiz else "Timed Quiz",
            "score_percent": att.score_percent,
            "correct_count": att.correct_count,
            "question_count": att.total_questions,
            "time_taken_seconds": att.time_taken_seconds,
            "created_at": att.created_at.isoformat(),
        }
        for att in quiz_attempts[:10]
    ]

    skill_improvement = []
    if profile:
        skill_improvement = [
            {
                "metric": "Overall Readiness",
                "previous_value": round(profile.previous_readiness_score, 1),
                "current_value": round(profile.overall_readiness_score, 1),
                "delta": round(profile.overall_readiness_score - profile.previous_readiness_score, 1),
            },
            {
                "metric": "Coding Score",
                "previous_value": round(profile.previous_coding_score, 1),
                "current_value": round(profile.coding_score, 1),
                "delta": round(profile.coding_score - profile.previous_coding_score, 1),
            },
            {
                "metric": "Aptitude Score",
                "previous_value": round(profile.previous_aptitude_score, 1),
                "current_value": round(profile.aptitude_score, 1),
                "delta": round(profile.aptitude_score - profile.previous_aptitude_score, 1),
            },
        ]

    overall = round(profile.overall_readiness_score, 1) if profile else 0.0

    return FullAnalyticsOut(
        placement_readiness={
            "overall_score": overall,
            "readiness_band": compute_readiness_band(overall),
            "coding_score": round(profile.coding_score, 1) if profile else 0.0,
            "aptitude_score": round(profile.aptitude_score, 1) if profile else 0.0,
            "interview_score": round(profile.interview_score, 1) if profile else 0.0,
            "resume_score": round(profile.resume_score, 1) if profile else 0.0,
        },
        question_stats={
            "total_questions_attempted": total_questions_attempted,
            "correct_answers": total_correct,
            "incorrect_answers": total_incorrect,
            "total_time_spent_seconds": total_time_spent,
        },
        coding_stats={
            "total_submissions": len(submissions),
            "accepted_submissions": len(accepted_subs),
            "unique_solved": unique_solved,
            "total_problems": total_coding_problems,
            "accuracy_avg": coding_acc_avg,
            "avg_solve_seconds": coding_avg_time,
            "easy_solved": profile.coding_easy_solved if profile else 0,
            "medium_solved": profile.coding_medium_solved if profile else 0,
            "hard_solved": profile.coding_hard_solved if profile else 0,
        },
        quiz_performance=quiz_perf_bars,
        assessment_scores=assessment_scores,
        topic_wise_accuracy=topic_wise_accuracy,
        strongest_topics=strongest_topics,
        weakest_topics=[
            {
                "topic": w.topic,
                "domain": w.domain,
                "mastery_percent": round(w.mastery_percent, 1),
                "impact_level": w.impact_level,
            }
            for w in weak_topics
        ],
        learning_progress=[
            {
                "title": m.title,
                "domain": m.domain,
                "completed_units": m.completed_units,
                "total_units": m.total_units,
                "progress_percent": round(m.progress_percent, 1),
            }
            for m in modules
        ],
        interview_scores=[
            InterviewScorePoint(
                id=iv.id,
                interview_type=iv.interview_type,
                overall_score=round(iv.overall_score or 0.0, 1),
                technical_score=round(iv.technical_score or 0.0, 1),
                communication_score=round(iv.communication_score or 0.0, 1),
                created_at=iv.created_at,
            )
            for iv in interviews
        ],
        daily_activity=DailyActivitySummary(
            tasks_completed=sum(1 for t in tasks if t.is_completed),
            tasks_total=len(tasks),
            coding_submissions=len(submissions),
            quiz_attempts=len(quiz_attempts) + len(topic_attempts),
            challenges_completed=challenge_wins,
            interviews_completed=len(interviews),
            streak_days=profile.streak_days if profile else 0,
            xp_points=profile.xp_points if profile else 0,
        ),
        skill_improvement=skill_improvement,
        readiness_trend=[
            {
                "label": pt.label,
                "coding_score": pt.coding_score,
                "aptitude_score": pt.aptitude_score,
                "readiness_score": pt.readiness_score,
            }
            for pt in trend_points
        ],
    )
