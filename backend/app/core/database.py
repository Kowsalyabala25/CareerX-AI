from collections.abc import Generator
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session

from app.core.config import get_settings

settings = get_settings()

connect_args = (
    {"check_same_thread": False}
    if settings.database_url.startswith("sqlite")
    else {}
)

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_profile_columns() -> None:
    """Safely add newly introduced columns on existing databases without dropping data."""
    inspector = inspect(engine)
    tables = inspector.get_table_names()

    if "users" in tables:
        user_cols = {col["name"] for col in inspector.get_columns("users")}
        with engine.begin() as conn:
            if "role" not in user_cols:
                conn.execute(
                    text("ALTER TABLE users ADD COLUMN role VARCHAR(20) NOT NULL DEFAULT 'student'")
                )
            if "is_demo" not in user_cols:
                conn.execute(
                    text("ALTER TABLE users ADD COLUMN is_demo BOOLEAN NOT NULL DEFAULT 0")
                )

    if "coding_problems" in tables:
        prob_cols = {col["name"] for col in inspector.get_columns("coding_problems")}
        if "subtopic" not in prob_cols:
            with engine.begin() as conn:
                conn.execute(
                    text("ALTER TABLE coding_problems ADD COLUMN subtopic VARCHAR(80) NOT NULL DEFAULT 'Core Patterns'")
                )

    if "topic_assessment_attempts" in tables:
        ta_cols = {col["name"] for col in inspector.get_columns("topic_assessment_attempts")}
        with engine.begin() as conn:
            if "assessment_type" not in ta_cols:
                conn.execute(
                    text("ALTER TABLE topic_assessment_attempts ADD COLUMN assessment_type VARCHAR(30) NOT NULL DEFAULT 'topic'")
                )
            if "week_key" not in ta_cols:
                conn.execute(
                    text("ALTER TABLE topic_assessment_attempts ADD COLUMN week_key VARCHAR(20) NOT NULL DEFAULT ''")
                )

    if "student_profiles" not in tables:
        return
    existing_cols = {col["name"] for col in inspector.get_columns("student_profiles")}
    migrations = {
        "xp_points": "INTEGER NOT NULL DEFAULT 0",
        "longest_streak": "INTEGER NOT NULL DEFAULT 0",
        "last_active_date": "VARCHAR(20) NOT NULL DEFAULT ''",
        "previous_readiness_score": "FLOAT NOT NULL DEFAULT 0.0",
        "previous_coding_score": "FLOAT NOT NULL DEFAULT 0.0",
        "previous_aptitude_score": "FLOAT NOT NULL DEFAULT 0.0",
    }
    with engine.begin() as conn:
        for col_name, col_def in migrations.items():
            if col_name not in existing_cols:
                conn.execute(
                    text(f"ALTER TABLE student_profiles ADD COLUMN {col_name} {col_def}")
                )

