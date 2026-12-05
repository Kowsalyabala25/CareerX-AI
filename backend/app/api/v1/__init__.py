from fastapi import APIRouter

from app.api.v1 import (
    admin,
    ai_skills,
    assessments,
    ats,
    auth,
    coding,
    dashboard,
    gamification,
    interviews,
    mentor,
    modules,
    personalized,
    profile,
    projects,
    quizzes,
    resume,
    tasks,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(tasks.router)
api_router.include_router(profile.router)
api_router.include_router(modules.router)
api_router.include_router(coding.router)
api_router.include_router(assessments.router)
api_router.include_router(quizzes.router)
api_router.include_router(gamification.router)
api_router.include_router(personalized.router)
api_router.include_router(mentor.router)
api_router.include_router(ai_skills.router)
api_router.include_router(interviews.router)
api_router.include_router(projects.router)
api_router.include_router(resume.router)
api_router.include_router(ats.router)
api_router.include_router(admin.router)
