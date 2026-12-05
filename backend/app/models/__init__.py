from app.core.database import Base
from app.models.ai import (
    AISkillRoadmap,
    InterviewSession,
    InterviewTurn,
    MentorMessage,
    MentorSession,
    ProjectRecommendation,
)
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
from app.models.quiz import Quiz, QuizAttempt, QuizQuestion, QuizQuestionResponse
from app.models.resume import ATSAnalysisReport, ResumeDocument
from app.models.user import PasswordResetToken, StudentProfile, User

__all__ = [
    "Base",
    "User",
    "StudentProfile",
    "PasswordResetToken",
    "DailyTask",
    "LearningModule",
    "WeakTopic",
    "RecommendedActivity",
    "PerformancePoint",
    "CodingProblem",
    "CodingSubmission",
    "Quiz",
    "QuizQuestion",
    "QuizAttempt",
    "QuizQuestionResponse",
    "GamifiedChallenge",
    "ChallengeAttempt",
    "DailyActivityLog",
    "Badge",
    "UserBadge",
    "XPTransaction",
    "TopicMistakeLog",
    "MentorSession",
    "MentorMessage",
    "AISkillRoadmap",
    "InterviewSession",
    "InterviewTurn",
    "ProjectRecommendation",
    "ResumeDocument",
    "ATSAnalysisReport",
    "QuestionBankItem",
    "TopicAssessmentAttempt",
    "TopicAssessmentItem",
]
