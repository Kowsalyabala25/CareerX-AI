import json
from sqlalchemy.orm import Session

from app.models.ai import InterviewSession, ProjectRecommendation
from app.models.analytics import TopicMistakeLog
from app.models.assessment import TopicAssessmentAttempt
from app.models.coding import CodingSubmission
from app.models.dashboard import LearningModule, WeakTopic
from app.models.quiz import QuizAttempt
from app.models.user import StudentProfile, User


def build_student_ai_context(db: Session, user: User) -> dict:
    """Collect real student profile, learning progress, coding, quiz, mistake, and interview records."""
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    modules = db.query(LearningModule).filter(LearningModule.user_id == user.id).all()
    weak_topics = (
        db.query(WeakTopic)
        .filter(WeakTopic.user_id == user.id)
        .order_by(WeakTopic.mastery_percent.asc())
        .all()
    )
    mistakes = (
        db.query(TopicMistakeLog)
        .filter(TopicMistakeLog.user_id == user.id)
        .order_by(TopicMistakeLog.occurrence_count.desc())
        .limit(6)
        .all()
    )
    submissions = (
        db.query(CodingSubmission)
        .filter(CodingSubmission.user_id == user.id)
        .order_by(CodingSubmission.created_at.desc())
        .limit(8)
        .all()
    )
    quizzes = (
        db.query(QuizAttempt)
        .filter(QuizAttempt.user_id == user.id)
        .order_by(QuizAttempt.created_at.desc())
        .limit(6)
        .all()
    )
    topic_assessments = (
        db.query(TopicAssessmentAttempt)
        .filter(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessmentAttempt.status == "completed",
        )
        .order_by(TopicAssessmentAttempt.created_at.desc())
        .limit(10)
        .all()
    )
    interviews = (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == user.id, InterviewSession.status == "completed")
        .order_by(InterviewSession.created_at.desc())
        .limit(5)
        .all()
    )
    projects = (
        db.query(ProjectRecommendation)
        .filter(ProjectRecommendation.user_id == user.id)
        .order_by(ProjectRecommendation.created_at.desc())
        .limit(4)
        .all()
    )

    context = {
        "student": {
            "name": user.full_name,
            "college": profile.college if profile else "",
            "branch": profile.branch if profile else "",
            "graduation_year": profile.graduation_year if profile else 2027,
            "target_role": profile.target_role if profile else "Software Development Engineer",
            "target_companies": profile.target_companies if profile else "",
            "preferred_language": profile.preferred_language if profile else "Python",
            "daily_study_goal_minutes": profile.daily_study_goal_minutes if profile else 90,
            "streak_days": profile.streak_days if profile else 1,
            "xp_points": profile.xp_points if profile else 0,
        },
        "readiness_scores": {
            "overall": profile.overall_readiness_score if profile else 0,
            "coding": profile.coding_score if profile else 0,
            "aptitude": profile.aptitude_score if profile else 0,
            "interview": profile.interview_score if profile else 0,
            "resume": profile.resume_score if profile else 0,
        },
        "learning_progress": [
            {
                "track": m.title,
                "domain": m.domain,
                "progress_percent": m.progress_percent,
            }
            for m in modules
        ],
        "weak_topics": [
            {
                "topic": w.topic,
                "domain": w.domain,
                "mastery_percent": w.mastery_percent,
                "impact": w.impact_level,
            }
            for w in weak_topics
        ],
        "repeated_mistakes": [
            {
                "topic": m.topic,
                "domain": m.domain,
                "pattern": m.mistake_pattern,
                "count": m.occurrence_count,
            }
            for m in mistakes
        ],
        "recent_coding_submissions": [
            {
                "problem": s.problem.title if s.problem else f"Problem #{s.problem_id}",
                "topic": s.problem.topic if s.problem else "DSA",
                "language": s.language,
                "status": s.status,
                "accuracy_percent": s.accuracy_percent,
                "time_taken_seconds": s.time_taken_seconds,
            }
            for s in submissions
        ],
        "recent_quiz_attempts": [
            {
                "quiz": q.quiz.title if q.quiz else f"Quiz #{q.quiz_id}",
                "category": q.quiz.category if q.quiz else "general",
                "score_percent": q.score_percent,
                "time_taken_seconds": q.time_taken_seconds,
            }
            for q in quizzes
        ],
        "recent_topic_assessments": [
            {
                "category": a.category,
                "topic": a.topic,
                "difficulty": a.difficulty,
                "score_percent": a.score_percent,
                "correct": a.correct_count,
                "total": a.question_count,
                "time_taken_seconds": a.time_taken_seconds,
            }
            for a in topic_assessments
        ],
        "recent_mock_interviews": [
            {
                "type": iv.interview_type,
                "difficulty": iv.difficulty,
                "overall_score": iv.overall_score,
                "technical_score": iv.technical_score,
                "communication_score": iv.communication_score,
            }
            for iv in interviews
        ],
        "recommended_projects": [
            {
                "title": p.title,
                "difficulty": p.difficulty,
                "technologies": p.technologies,
            }
            for p in projects
        ],
    }
    return context


def format_student_context_prompt(context: dict) -> str:
    """Serialize student context compactly for LLM system prompts."""
    return json.dumps(context, indent=2)
