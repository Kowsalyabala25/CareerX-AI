from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter(prefix="/modules", tags=["Module Architecture"])


class ModuleContract(BaseModel):
    slug: str
    route_path: str
    title: str
    stage: str
    status: str
    summary: str
    planned_endpoints: list[str]
    data_dependencies: list[str]
    capabilities: list[str]


MODULE_CATALOG: dict[str, ModuleContract] = {
    "mentor": ModuleContract(
        slug="mentor",
        route_path="/mentor",
        title="AI Career Mentor",
        stage="Stage 3",
        status="live",
        summary="Personalized career guidance, programming coaching, and placement strategies grounded in your live profile, coding, quiz, and interview history.",
        planned_endpoints=[
            "GET /api/v1/mentor/status",
            "POST /api/v1/mentor/sessions",
            "POST /api/v1/mentor/sessions/{id}/messages",
        ],
        data_dependencies=["StudentProfile", "WeakTopic", "PerformancePoint"],
        capabilities=[
            "Target-role readiness gap explanations",
            "Adaptive 7-day study sprint generation",
            "Context-aware follow-up coaching",
        ],
    ),
    "coding": ModuleContract(
        slug="coding",
        route_path="/coding",
        title="Coding Practice",
        stage="Stage 2",
        status="live",
        summary="Company-tagged DSA problem sets in Python, Java, C, and C++ with sandboxed test-case execution and submission history.",
        planned_endpoints=[
            "GET /api/v1/coding/problems",
            "POST /api/v1/coding/submissions",
            "GET /api/v1/coding/stats",
        ],
        data_dependencies=["CodingSubmission", "WeakTopic", "StudentProfile"],
        capabilities=[
            "Topic & difficulty filters aligned to weak topics",
            "Execution test-case verification & runtime telemetry",
            "Automatic readiness score recalculation",
        ],
    ),
    "challenges": ModuleContract(
        slug="challenges",
        route_path="/challenges",
        title="Daily Challenges",
        stage="Stage 2",
        status="live",
        summary="Time-boxed daily placement problems, debugging quests, find-the-output, and identify-the-error challenges with XP, badges, and leaderboards.",
        planned_endpoints=[
            "GET /api/v1/gamification/overview",
            "POST /api/v1/gamification/challenges/{slug}/submit",
            "GET /api/v1/gamification/leaderboard",
        ],
        data_dependencies=["StudentProfile.streak_days", "GamifiedChallenge", "UserBadge"],
        capabilities=[
            "Daily curated problem & debugging sandbox",
            "Find-the-output & identify-the-error mini-games",
            "XP points, achievement badges & live leaderboard",
        ],
    ),
    "quizzes": ModuleContract(
        slug="quizzes",
        route_path="/quizzes",
        title="Quizzes & Aptitude",
        stage="Stage 2",
        status="live",
        summary="Timed Programming, Aptitude, and Technical MCQ assessments with automatic scoring, explanations, and attempt history.",
        planned_endpoints=[
            "GET /api/v1/quizzes",
            "POST /api/v1/quizzes/{slug}/submit",
            "GET /api/v1/quizzes/history/all",
        ],
        data_dependencies=["QuizAttempt", "WeakTopic", "StudentProfile.aptitude_score"],
        capabilities=[
            "Timed countdown assessment runner",
            "Detailed per-question answer explanations",
            "Automatic weak topic & mistake detection",
        ],
    ),
    "skills": ModuleContract(
        slug="skills",
        route_path="/skills",
        title="Skill Analysis",
        stage="Stage 2",
        status="live",
        summary="Personalized learning engine analyzing coding and quiz performance, repeated mistakes, recommended exercises, and daily learning plans.",
        planned_endpoints=[
            "GET /api/v1/personalized/insights",
            "POST /api/v1/personalized/generate-plan",
        ],
        data_dependencies=["TopicMistakeLog", "CodingSubmission", "QuizAttempt"],
        capabilities=[
            "Topic accuracy breakdown & weak topic detection",
            "Repeated mistake tracking across attempts",
            "One-click personalized daily learning plan generation",
        ],
    ),
    "interviews": ModuleContract(
        slug="interviews",
        route_path="/interviews",
        title="Mock Interviews",
        stage="Stage 3",
        status="live",
        summary="Dynamic AI technical, HR, Java, Python, and aptitude interviews with live answer evaluation and structured performance reports.",
        planned_endpoints=[
            "POST /api/v1/interviews",
            "POST /api/v1/interviews/{id}/answer",
            "GET /api/v1/interviews/{id}",
        ],
        data_dependencies=["StudentProfile.interview_score", "InterviewSession", "InterviewTurn"],
        capabilities=[
            "Technical, HR, Java, Python & Aptitude tracks",
            "Technical correctness & communication scoring",
            "End-of-interview actionable performance report",
        ],
    ),
    "projects": ModuleContract(
        slug="projects",
        route_path="/projects",
        title="Project Recommendations",
        stage="Stage 3",
        status="live",
        summary="AI-generated portfolio projects tailored to your skills, interests, experience level, and career goals with verified GitHub references.",
        planned_endpoints=[
            "GET /api/v1/projects",
            "POST /api/v1/projects/recommend",
        ],
        data_dependencies=["StudentProfile.target_role", "ProjectRecommendation"],
        capabilities=[
            "Problem statement, tech stack & core features",
            "Step-by-step development roadmap",
            "Live GitHub API verified repository links",
        ],
    ),
    "resume": ModuleContract(
        slug="resume",
        route_path="/resume",
        title="Resume Builder",
        stage="Stage 4",
        status="live",
        summary="Structured single-column ATS-safe resume editor with live templates, AI summary generation, and ReportLab PDF export.",
        planned_endpoints=[
            "GET /api/v1/resume",
            "PUT /api/v1/resume",
            "POST /api/v1/resume/generate-summary",
            "GET /api/v1/resume/export-pdf",
        ],
        data_dependencies=["StudentProfile", "ResumeDocument"],
        capabilities=[
            "Structured JSON resume schema in PostgreSQL",
            "LLM-generated professional summary",
            "Multi-template deterministic PDF download",
        ],
    ),
    "ats": ModuleContract(
        slug="ats",
        route_path="/ats",
        title="ATS Analyzer",
        stage="Stage 4",
        status="live",
        summary="PDF/DOCX resume extraction and job-description matching with transparent estimated compatibility scoring and section feedback.",
        planned_endpoints=[
            "POST /api/v1/ats/analyze",
            "GET /api/v1/ats/history",
        ],
        data_dependencies=["StudentProfile.resume_score", "ATSAnalysisReport"],
        capabilities=[
            "PDF & DOCX text extraction",
            "JD keyword overlap & skill gap identification",
            "Transparent estimated compatibility breakdown",
        ],
    ),
    "analytics": ModuleContract(
        slug="analytics",
        route_path="/analytics",
        title="Performance Analytics",
        stage="Stage 4",
        status="live",
        summary="Database-backed coding, quiz, interview, weak topic, daily activity, and placement readiness analytics.",
        planned_endpoints=[
            "GET /api/v1/personalized/insights",
            "GET /api/v1/personalized/full-analytics",
        ],
        data_dependencies=["PerformancePoint", "CodingSubmission", "QuizAttempt", "InterviewSession"],
        capabilities=[
            "8-pillar database-driven analytics dashboard",
            "Previous vs current skill improvement deltas",
            "Interview & quiz category breakdowns",
        ],
    ),
}


@router.get("", response_model=list[ModuleContract])
def list_module_contracts(
    _: User = Depends(get_current_user),
) -> list[ModuleContract]:
    """Return backend integration contracts and implementation stages for workspace modules."""
    return list(MODULE_CATALOG.values())


@router.get("/{slug}", response_model=ModuleContract)
def get_module_contract(
    slug: str,
    _: User = Depends(get_current_user),
) -> ModuleContract:
    contract = MODULE_CATALOG.get(slug)
    if not contract:
        raise HTTPException(status_code=404, detail="Module contract not found.")
    return contract
