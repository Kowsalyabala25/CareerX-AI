from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine, ensure_profile_columns
import app.models  # noqa: F401
from app.services.content_seed import seed_all_stage2_content
from app.services.onboarding import ensure_demo_user
from app.services.personalization import reconcile_legacy_fake_data

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create database tables, apply lightweight migrations, and seed initial content."""
    Base.metadata.create_all(bind=engine)
    ensure_profile_columns()
    db = SessionLocal()
    try:
        ensure_demo_user(db)
        seed_all_stage2_content(db)
        reconcile_legacy_fake_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="CareerX AI – Intelligent Personalized Career Development and Placement Readiness Platform API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    """Service liveness endpoint."""
    return {"status": "ok", "service": settings.app_name}


app.include_router(api_router, prefix=settings.api_v1_prefix)
