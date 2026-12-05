from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.user import StudentProfile, User
from app.models.dashboard import (
    LearningModule,
    RecommendedActivity,
)


def compute_readiness_band(score: float) -> str:
    """Map numeric readiness score to placement readiness tier."""
    if score >= 85:
        return "Interview Ready"
    if score >= 70:
        return "Strong Contender"
    if score >= 55:
        return "Building Momentum"
    if score > 0:
        return "Foundation Stage"
    return "Getting Started"


def seed_student_workspace(
    db: Session,
    user: User,
    *,
    college: str = "",
    branch: str = "Computer Science",
    graduation_year: int = 2027,
    target_role: str = "Software Development Engineer",
) -> StudentProfile:
    """Initialize a new student workspace with ZERO progress and clean learning tracks."""
    profile = StudentProfile(
        user_id=user.id,
        college=college,
        branch=branch,
        graduation_year=graduation_year,
        target_role=target_role,
        target_companies="Product Startups, Tier-1 Tech",
        preferred_language="Python",
        daily_study_goal_minutes=90,
        theme_preference="dark",
        streak_days=0,
        xp_points=0,
        overall_readiness_score=0.0,
        previous_readiness_score=0.0,
        coding_score=0.0,
        previous_coding_score=0.0,
        aptitude_score=0.0,
        previous_aptitude_score=0.0,
        interview_score=0.0,
        resume_score=0.0,
        coding_easy_solved=0,
        coding_medium_solved=0,
        coding_hard_solved=0,
        aptitude_accuracy=0.0,
        aptitude_tests_taken=0,
    )
    db.add(profile)

    modules = [
        LearningModule(
            user_id=user.id,
            title="Java Fundamentals & OOP Mastery",
            domain="Java",
            completed_units=0,
            total_units=10,
            progress_percent=0.0,
            route_path="/quizzes",
            status="not_started",
        ),
        LearningModule(
            user_id=user.id,
            title="Data Structures & Algorithms Practice",
            domain="DSA",
            completed_units=0,
            total_units=50,
            progress_percent=0.0,
            route_path="/coding",
            status="not_started",
        ),
        LearningModule(
            user_id=user.id,
            title="Quantitative, Logical & Verbal Aptitude",
            domain="Aptitude",
            completed_units=0,
            total_units=9,
            progress_percent=0.0,
            route_path="/quizzes",
            status="not_started",
        ),
        LearningModule(
            user_id=user.id,
            title="AI Mock Interviews & Resume Readiness",
            domain="Interviews",
            completed_units=0,
            total_units=4,
            progress_percent=0.0,
            route_path="/interviews",
            status="not_started",
        ),
    ]
    db.add_all(modules)

    activities = [
        RecommendedActivity(
            user_id=user.id,
            title="Start Your First Topic-Wise Assessment",
            description="Benchmark your Java, DSA, or Aptitude baseline with a timed assessment.",
            category="Assessment",
            estimated_minutes=10,
            xp_reward=50,
            priority_rank=1,
            route_path="/quizzes",
        ),
        RecommendedActivity(
            user_id=user.id,
            title="Solve Your First DSA Coding Problem",
            description="Write and evaluate code in Python, Java, C, or C++ against real test cases.",
            category="Coding Practice",
            estimated_minutes=20,
            xp_reward=40,
            priority_rank=2,
            route_path="/coding",
        ),
        RecommendedActivity(
            user_id=user.id,
            title="Upload Resume for Estimated ATS Compatibility Check",
            description="Check keyword overlap against your target role job description.",
            category="ATS Analyzer",
            estimated_minutes=10,
            xp_reward=25,
            priority_rank=3,
            route_path="/ats",
        ),
    ]
    db.add_all(activities)

    return profile


def _provision_admin_account(
    db: Session,
    email: str,
    password: str,
    full_name: str,
) -> None:
    """Create or ensure an administrator account without touching unrelated users."""
    normalized = email.strip().lower()
    existing = db.query(User).filter(User.email == normalized).first()
    if not existing:
        admin_user = User(
            email=normalized,
            full_name=full_name.strip() or "CareerX Administrator",
            hashed_password=hash_password(password),
            role="admin",
            is_demo=False,
            is_active=True,
        )
        db.add(admin_user)
        db.flush()
        seed_student_workspace(
            db,
            admin_user,
            college="CareerX HQ",
            branch="Administration",
            graduation_year=2026,
            target_role="Platform Admin",
        )
    else:
        existing.role = "admin"
        existing.is_active = True


def ensure_demo_user(db: Session) -> None:
    """
    Seed demo student and development admin ONLY in non-production environments.
    In production (ENVIRONMENT=production), never create default demo/admin accounts;
    only bootstrap an admin if explicit strong ADMIN_EMAIL + ADMIN_PASSWORD are provided.
    """
    settings = get_settings()

    # Remove legacy synthetic peer accounts if present from earlier builds
    legacy_peers = (
        "ananya.rao@careerx.ai",
        "rohan.kapoor@careerx.ai",
        "sneha.iyer@careerx.ai",
    )
    for peer_email in legacy_peers:
        peer = db.query(User).filter(User.email == peer_email).first()
        if peer:
            db.delete(peer)

    if settings.is_production:
        if settings.admin_email.strip() and settings.admin_password:
            _provision_admin_account(
                db,
                email=settings.admin_email,
                password=settings.admin_password,
                full_name=settings.admin_full_name,
            )
        db.commit()
        return

    # Local Development / Test seeding only
    if settings.enable_demo_seed:
        demo_email = "student@careerx.ai"
        existing_demo = db.query(User).filter(User.email == demo_email).first()
        if not existing_demo:
            demo_user = User(
                email=demo_email,
                full_name="Aarav Mehta (DEMO)",
                hashed_password=hash_password("CareerX@2026"),
                role="student",
                is_demo=True,
                is_active=True,
            )
            db.add(demo_user)
            db.flush()
            seed_student_workspace(
                db,
                demo_user,
                college="National Institute of Technology",
                branch="Computer Science & Engineering",
                graduation_year=2027,
                target_role="Software Development Engineer",
            )
        else:
            existing_demo.is_demo = True
            if "(DEMO)" not in existing_demo.full_name:
                existing_demo.full_name = f"{existing_demo.full_name} (DEMO)"

        admin_email = settings.admin_email.strip() or "admin@careerx.ai"
        admin_pw = settings.admin_password or "AdminX@2026"
        _provision_admin_account(
            db,
            email=admin_email,
            password=admin_pw,
            full_name=settings.admin_full_name,
        )
    elif settings.admin_email.strip() and settings.admin_password:
        _provision_admin_account(
            db,
            email=settings.admin_email,
            password=settings.admin_password,
            full_name=settings.admin_full_name,
        )

    db.commit()
