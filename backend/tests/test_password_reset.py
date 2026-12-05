"""End-to-end verification tests for CareerX AI Password Reset flow."""
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse
import uuid
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.main import app
from app.models.user import PasswordResetToken


def test_password_reset_flow_and_security():
    email = f"reset_test_{uuid.uuid4().hex[:8]}@careerx.ai"
    old_pw = "InitialPass@123"
    new_pw = "UpdatedStrong@456"

    with TestClient(app) as client:
        # 1. Register user
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Reset Tester",
                "email": email,
                "password": old_pw,
                "college": "CareerX Tech",
                "branch": "CSE",
                "graduation_year": 2027,
                "target_role": "SDE",
            },
        )
        assert reg.status_code == 201, reg.text

        # 2. Unknown email -> safe generic response, no token leaked
        unknown = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "nonexistent_student@careerx.ai"},
        )
        assert unknown.status_code == 200
        assert unknown.json()["delivery_mode"] == "none"
        assert unknown.json()["dev_reset_link"] is None

        # 3. Request first reset link -> then request a second one (first must become invalid)
        req1 = client.post("/api/v1/auth/forgot-password", json={"email": email})
        assert req1.status_code == 200
        link1 = req1.json()["dev_reset_link"]
        assert link1
        token1 = parse_qs(urlparse(link1).query)["token"][0]

        req2 = client.post("/api/v1/auth/forgot-password", json={"email": email})
        assert req2.status_code == 200
        link2 = req2.json()["dev_reset_link"]
        assert link2
        token2 = parse_qs(urlparse(link2).query)["token"][0]
        assert token1 != token2

        # Old token1 must be invalidated
        val1 = client.get(f"/api/v1/auth/reset-password/validate?token={token1}")
        assert val1.status_code == 200
        assert val1.json()["valid"] is False

        # Active token2 must validate cleanly with masked email hint
        val2 = client.get(f"/api/v1/auth/reset-password/validate?token={token2}")
        assert val2.status_code == 200
        assert val2.json()["valid"] is True
        assert val2.json()["email_hint"] is not None

        # 4. Confirm password reset with token2
        reset_res = client.post(
            "/api/v1/auth/reset-password",
            json={"token": token2, "new_password": new_pw},
        )
        assert reset_res.status_code == 200, reset_res.text

        # Token2 cannot be reused
        reuse = client.post(
            "/api/v1/auth/reset-password",
            json={"token": token2, "new_password": "AnotherPass@789"},
        )
        assert reuse.status_code == 400

        # 5. Old password rejected, new password signs in cleanly
        fail_login = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": old_pw},
        )
        assert fail_login.status_code == 401

        ok_login = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": new_pw},
        )
        assert ok_login.status_code == 200, ok_login.text
        assert ok_login.json()["user"]["email"] == email

        # 6. Expired token rejected cleanly
        req3 = client.post("/api/v1/auth/forgot-password", json={"email": email})
        token3 = parse_qs(urlparse(req3.json()["dev_reset_link"]).query)["token"][0]
        db = SessionLocal()
        try:
            row = db.query(PasswordResetToken).order_by(PasswordResetToken.id.desc()).first()
            row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
            db.commit()
        finally:
            db.close()

        expired_val = client.get(f"/api/v1/auth/reset-password/validate?token={token3}")
        assert expired_val.json()["valid"] is False
        expired_confirm = client.post(
            "/api/v1/auth/reset-password",
            json={"token": token3, "new_password": "ExpiredTest@123"},
        )
        assert expired_confirm.status_code == 400


if __name__ == "__main__":
    test_password_reset_flow_and_security()
    print("ALL PASSWORD RESET TESTS PASSED")
