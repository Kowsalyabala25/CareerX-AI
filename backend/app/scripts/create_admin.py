"""Secure CLI utility to create or promote a CareerX AI administrator without hardcoded defaults.

Usage:
    cd backend
    python -m app.scripts.create_admin --email admin@yourdomain.com
"""
import argparse
from getpass import getpass
import sys

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
import app.models  # noqa: F401
from app.models.user import User
from app.services.onboarding import seed_student_workspace

FORBIDDEN_DEFAULTS = {"AdminX@2026", "CareerX@2026", "admin123", "password123"}


def main() -> int:
    settings = get_settings()
    parser = argparse.ArgumentParser(description="Create or promote a CareerX AI admin user.")
    parser.add_argument("--email", default=settings.admin_email.strip(), help="Admin email address")
    parser.add_argument("--name", default=settings.admin_full_name or "CareerX Administrator", help="Full name")
    args = parser.parse_args()

    email = (args.email or input("Admin email: ")).strip().lower()
    if "@" not in email:
        print("Error: valid email address is required.", file=sys.stderr)
        return 1

    password = settings.admin_password or getpass("Admin password (min 12 chars): ")
    if len(password) < 12 or password in FORBIDDEN_DEFAULTS:
        print(
            "Error: password must be at least 12 characters and cannot match a default dev password.",
            file=sys.stderr,
        )
        return 1

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.hashed_password = hash_password(password)
            user.role = "admin"
            user.is_active = True
            user.is_demo = False
            action = "Updated"
        else:
            user = User(
                email=email,
                full_name=args.name.strip() or "CareerX Administrator",
                hashed_password=hash_password(password),
                role="admin",
                is_demo=False,
                is_active=True,
            )
            db.add(user)
            db.flush()
            seed_student_workspace(
                db,
                user,
                college="CareerX HQ",
                branch="Administration",
                graduation_year=2026,
                target_role="Platform Admin",
            )
            action = "Created"
        db.commit()
        print(f"{action} administrator account: {email}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
