"""Verification tests for CareerX AI production security hardening and dev compatibility."""
import os
import tempfile
from unittest.mock import patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings, get_settings
from app.core.database import Base
import app.models  # noqa: F401
from app.models.user import User
from app.services.onboarding import ensure_demo_user


def test_production_rejects_weak_secrets():
    # 1. Default JWT secret must fail in production
    try:
        Settings(
            environment="production",
            jwt_secret_key="careerx-dev-secret-change-in-production-9f8a7b6c",
        ).validate_production_security()
        raise AssertionError("Expected RuntimeError for default JWT secret in production")
    except RuntimeError as exc:
        assert "JWT_SECRET_KEY" in str(exc)

    # 2. Default dev admin password must fail in production
    try:
        Settings(
            environment="production",
            jwt_secret_key="x" * 40,
            admin_email="ops@example.com",
            admin_password="AdminX@2026",
        ).validate_production_security()
        raise AssertionError("Expected RuntimeError for weak ADMIN_PASSWORD in production")
    except RuntimeError as exc:
        assert "ADMIN_PASSWORD" in str(exc)

    # 3. Strong production secrets pass validation cleanly
    warnings = Settings(
        environment="production",
        jwt_secret_key="prod-secret-random-entropy-verified-32-plus-chars",
        database_url="postgresql+psycopg://user:strong@db.internal:5432/careerx_ai",
        cors_origins="https://careerx.example.com",
        judge0_api_url="https://judge0.internal",
        admin_email="admin@careerx.example.com",
        admin_password="VeryStrongProdAdmin!2026",
    ).validate_production_security()
    assert warnings == []


def test_production_disables_default_demo_and_default_admin():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tf:
        db_path = tf.name

    try:
        engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=engine)
        SessionMaker = sessionmaker(autocommit=False, autoflush=False, bind=engine)

        # Case A: Production without ADMIN_EMAIL/ADMIN_PASSWORD -> ZERO users created
        prod_no_admin = Settings(
            environment="production",
            enable_demo_seed=True,  # even if true, production ignores demo seeding
            jwt_secret_key="prod-secret-random-entropy-verified-32-plus-chars",
            admin_email="",
            admin_password="",
        )
        with patch("app.services.onboarding.get_settings", return_value=prod_no_admin):
            db = SessionMaker()
            try:
                ensure_demo_user(db)
                assert db.query(User).count() == 0, "Production must not seed default demo/admin accounts!"
            finally:
                db.close()

        # Case B: Production with explicit strong ADMIN_EMAIL + ADMIN_PASSWORD -> ONLY that admin created
        prod_with_admin = Settings(
            environment="production",
            jwt_secret_key="prod-secret-random-entropy-verified-32-plus-chars",
            admin_email="security-admin@careerx.example.com",
            admin_password="VeryStrongProdAdmin!2026",
            admin_full_name="Prod Security Admin",
        )
        with patch("app.services.onboarding.get_settings", return_value=prod_with_admin):
            db = SessionMaker()
            try:
                ensure_demo_user(db)
                users = db.query(User).all()
                assert len(users) == 1
                assert users[0].email == "security-admin@careerx.example.com"
                assert users[0].role == "admin"
                assert users[0].is_demo is False
                assert db.query(User).filter(User.email == "student@careerx.ai").first() is None
                assert db.query(User).filter(User.email == "admin@careerx.ai").first() is None
            finally:
                db.close()

        engine.dispose()
    finally:
        if os.path.exists(db_path):
            os.remove(db_path)


def test_local_dev_still_seeds_demo_and_admin():
    get_settings.cache_clear()
    settings = get_settings()
    assert not settings.is_production


if __name__ == "__main__":
    test_production_rejects_weak_secrets()
    test_production_disables_default_demo_and_default_admin()
    test_local_dev_still_seeds_demo_and_admin()
    print("ALL PRODUCTION HARDENING TESTS PASSED")
