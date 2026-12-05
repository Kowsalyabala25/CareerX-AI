"""End-to-end & unit verification suite for CareerX AI Dashboard, XP, Levels, Streaks, 6 Daily Games, Weekly Tests, and Student Isolation."""
from datetime import date, timedelta
import uuid
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.main import app
from app.models.gamification import DailyActivityLog
from app.models.user import StudentProfile, User
from app.services.personalization import compute_level_info, recompute_streaks_from_logs


def test_level_tiers_and_consecutive_streak_logic():
    # 1. All 5 XP levels
    assert compute_level_info(0)["level_name"] == "Beginner"
    assert compute_level_info(249)["level_name"] == "Beginner"
    assert compute_level_info(250)["level_name"] == "Learner"
    assert compute_level_info(600)["level_name"] == "Problem Solver"
    assert compute_level_info(1200)["level_name"] == "Skilled Coder"
    assert compute_level_info(2200)["level_name"] == "Placement Ready"

    # 2. Streak calculation strictly from real DailyActivityLog dates (with gap)
    with TestClient(app) as client:
        email = f"streak_unit_{uuid.uuid4().hex[:8]}@careerx.ai"
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Streak Unit Tester",
                "email": email,
                "password": "StrongPassword@123",
                "college": "CareerX Tech",
                "branch": "CSE",
                "graduation_year": 2027,
                "target_role": "SDE",
            },
        )
        assert reg.status_code == 201, reg.text
        uid = reg.json()["user"]["id"]

        db = SessionLocal()
        try:
            today = date.today()
            # Older 5-day streak separated by a gap, plus 3-day current streak ending today
            dates = [
                today - timedelta(days=14),
                today - timedelta(days=13),
                today - timedelta(days=12),
                today - timedelta(days=11),
                today - timedelta(days=10),
                today - timedelta(days=2),
                today - timedelta(days=1),
                today,
            ]
            for d in dates:
                db.add(DailyActivityLog(user_id=uid, activity_date=d.isoformat(), activities_count=1, xp_earned=25))
            db.flush()
            prof = db.query(StudentProfile).filter(StudentProfile.user_id == uid).first()
            cur, longest, _ = recompute_streaks_from_logs(db, prof)
            assert cur == 3, f"Expected current streak 3, got {cur}"
            assert longest == 5, f"Expected longest streak 5, got {longest}"
            db.commit()
        finally:
            db.close()


def test_legacy_fake_count_fixed_and_full_dashboard_upgrade():
    email_a = f"student_a_{uuid.uuid4().hex[:8]}@careerx.ai"
    email_b = f"student_b_{uuid.uuid4().hex[:8]}@careerx.ai"

    with TestClient(app) as client:
        # 1. Verify legacy real student account (balabkowsalya@gmail.com if present) was reconciled cleanly (1 solved, NOT 17!)
        db = SessionLocal()
        try:
            legacy_user = db.query(User).filter(User.email == "balabkowsalya@gmail.com").first()
            if legacy_user and legacy_user.profile:
                total_profile_solved = (
                    legacy_user.profile.coding_easy_solved
                    + legacy_user.profile.coding_medium_solved
                    + legacy_user.profile.coding_hard_solved
                )
                assert total_profile_solved == 1, f"Expected 1 solved for Kowsalya, got {total_profile_solved}"
        finally:
            db.close()

        # 2. Register Student A -> verify strict ZERO progress across every dashboard module
        reg_a = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Student Alpha",
                "email": email_a,
                "password": "StrongPassword@123",
                "college": "MIT",
                "branch": "CSE",
                "graduation_year": 2027,
                "target_role": "Backend Engineer",
            },
        )
        assert reg_a.status_code == 201, reg_a.text
        headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}

        dash_zero = client.get("/api/v1/dashboard", headers=headers_a).json()
        assert dash_zero["coding_performance"]["total_solved"] == 0
        assert dash_zero["coding_performance"]["attempted_count"] == 0
        assert dash_zero["coding_performance"]["failed_count"] == 0
        assert dash_zero["coding_performance"]["total_submissions"] == 0
        assert dash_zero["xp_summary"]["xp_points"] == 0
        assert dash_zero["xp_summary"]["level_name"] == "Beginner"
        assert dash_zero["xp_summary"]["recent_history"] == []
        assert dash_zero["streak_summary"]["current_streak"] == 0
        assert dash_zero["streak_summary"]["longest_streak"] == 0
        assert dash_zero["streak_summary"]["streak_active_today"] is False
        assert len(dash_zero["streak_summary"]["weekly_calendar"]) == 7
        assert all(not d["completed"] for d in dash_zero["streak_summary"]["weekly_calendar"])
        assert dash_zero["weekly_tests"]["completed_count"] == 0
        assert dash_zero["weekly_tests"]["total_count"] == 3
        assert len(dash_zero["todays_challenges"]) == 6
        assert dash_zero["strong_topics"] == []
        assert dash_zero["weak_topics"] == []

        # 3. Failed coding submission -> attempted=1, solved=0, failed=1, 0 XP, 0 streak
        fail_res = client.post(
            "/api/v1/coding/problems/two-sum-indices/submit",
            headers=headers_a,
            json={"language": "python", "source_code": "print('999 999')", "time_taken_seconds": 15},
        )
        assert fail_res.status_code == 200, fail_res.text
        assert fail_res.json()["is_accepted"] is False

        dash_after_fail = client.get("/api/v1/dashboard", headers=headers_a).json()
        assert dash_after_fail["coding_performance"]["attempted_count"] == 1
        assert dash_after_fail["coding_performance"]["total_solved"] == 0
        assert dash_after_fail["coding_performance"]["failed_count"] == 1
        assert dash_after_fail["xp_summary"]["xp_points"] == 0
        assert dash_after_fail["streak_summary"]["current_streak"] == 0

        # 4. Solved coding problem once -> unique solved=1, attempted=1, failed=0, XP earned + streak=1
        py_two_sum = (
            "n = int(input().strip())\n"
            "nums = list(map(int, input().split()))\n"
            "target = int(input().strip())\n"
            "seen = {}\n"
            "for i, x in enumerate(nums):\n"
            "    if target - x in seen:\n"
            "        print(seen[target - x], i)\n"
            "        break\n"
            "    seen[x] = i\n"
        )
        ok_res_1 = client.post(
            "/api/v1/coding/problems/two-sum-indices/submit",
            headers=headers_a,
            json={"language": "python", "source_code": py_two_sum, "time_taken_seconds": 30},
        )
        assert ok_res_1.status_code == 200, ok_res_1.text
        assert ok_res_1.json()["is_accepted"] is True

        dash_after_1 = client.get("/api/v1/dashboard", headers=headers_a).json()
        xp_after_1 = dash_after_1["xp_summary"]["xp_points"]
        assert dash_after_1["coding_performance"]["total_solved"] == 1
        assert dash_after_1["coding_performance"]["attempted_count"] == 1
        assert dash_after_1["coding_performance"]["failed_count"] == 0
        assert dash_after_1["coding_performance"]["total_submissions"] == 2
        assert xp_after_1 >= 40
        assert dash_after_1["streak_summary"]["current_streak"] == 1
        assert dash_after_1["streak_summary"]["streak_active_today"] is True

        # 5. Re-submit the SAME problem -> verify count stays 1 AND NO DUPLICATE XP awarded!
        ok_res_2 = client.post(
            "/api/v1/coding/problems/two-sum-indices/submit",
            headers=headers_a,
            json={"language": "python", "source_code": py_two_sum, "time_taken_seconds": 25},
        )
        assert ok_res_2.status_code == 200
        dash_after_dup = client.get("/api/v1/dashboard", headers=headers_a).json()
        assert dash_after_dup["coding_performance"]["total_solved"] == 1
        assert dash_after_dup["coding_performance"]["total_submissions"] == 3
        assert dash_after_dup["xp_summary"]["xp_points"] == xp_after_1, "Duplicate solve XP should be blocked!"

        # 6. Test Aptitude Speed Test & Weak-Topic Challenge + duplicate daily XP prevention
        for game_type in ("aptitude_speed", "weak_topic"):
            start_q = client.post(
                "/api/v1/gamification/daily-games/quick-test/start",
                headers=headers_a,
                json={"game_type": game_type},
            )
            assert start_q.status_code == 201, start_q.text
            q_sess = start_q.json()
            assert len(q_sess["questions"]) == 5

            sub_q = client.post(
                f"/api/v1/assessments/{q_sess['id']}/submit",
                headers=headers_a,
                json={
                    "answers": [
                        {"item_id": q["item_id"], "selected_option_index": 0, "marked_for_review": False}
                        for q in q_sess["questions"]
                    ],
                    "time_taken_seconds": 60,
                    "timed_out": False,
                },
            )
            assert sub_q.status_code == 200, sub_q.text
            assert sub_q.json()["xp_earned"] > 0

        # Replay aptitude_speed same day -> 0 duplicate XP
        replay_start = client.post(
            "/api/v1/gamification/daily-games/quick-test/start",
            headers=headers_a,
            json={"game_type": "aptitude_speed"},
        ).json()
        replay_sub = client.post(
            f"/api/v1/assessments/{replay_start['id']}/submit",
            headers=headers_a,
            json={
                "answers": [
                    {"item_id": q["item_id"], "selected_option_index": 0, "marked_for_review": False}
                    for q in replay_start["questions"]
                ],
                "time_taken_seconds": 45,
                "timed_out": False,
            },
        )
        assert replay_sub.status_code == 200
        assert replay_sub.json()["xp_earned"] == 0, "Duplicate daily game XP must be 0!"

        # 7. Weekly Tests (Java 15 Qs, DSA 15 Qs, Aptitude 20 Qs) + duplicate week XP check
        weekly_cat = client.get("/api/v1/assessments/weekly", headers=headers_a).json()
        assert weekly_cat["total_count"] == 3
        for cat, q_cnt in [("Java", 15), ("DSA", 15), ("Aptitude", 20)]:
            w_start = client.post(
                "/api/v1/assessments/weekly/start",
                headers=headers_a,
                json={"category": cat, "question_count": q_cnt},
            )
            assert w_start.status_code == 201, w_start.text
            ws = w_start.json()
            assert len(ws["questions"]) == q_cnt
            assert all("correct_option_index" not in q for q in ws["questions"])

            w_sub = client.post(
                f"/api/v1/assessments/{ws['id']}/submit",
                headers=headers_a,
                json={
                    "answers": [
                        {"item_id": q["item_id"], "selected_option_index": 1, "marked_for_review": False}
                        for q in ws["questions"]
                    ],
                    "time_taken_seconds": 300,
                    "timed_out": False,
                },
            )
            assert w_sub.status_code == 200, w_sub.text
            assert w_sub.json()["xp_earned"] > 0
            assert len(w_sub.json()["review"]) == q_cnt

        # Retake Weekly Java same week -> 0 duplicate XP
        retake_w = client.post(
            "/api/v1/assessments/weekly/start",
            headers=headers_a,
            json={"category": "Java", "question_count": 15},
        ).json()
        retake_sub = client.post(
            f"/api/v1/assessments/{retake_w['id']}/submit",
            headers=headers_a,
            json={
                "answers": [
                    {"item_id": q["item_id"], "selected_option_index": 0, "marked_for_review": False}
                    for q in retake_w["questions"]
                ],
                "time_taken_seconds": 200,
                "timed_out": False,
            },
        )
        assert retake_sub.status_code == 200
        assert retake_sub.json()["xp_earned"] == 0, "Weekly retake XP must be 0!"

        dash_a_final = client.get("/api/v1/dashboard", headers=headers_a).json()
        assert dash_a_final["weekly_tests"]["completed_count"] == 3
        assert dash_a_final["xp_summary"]["xp_points"] >= 250
        assert dash_a_final["xp_summary"]["level_name"] != "Beginner"

        # 8. Strict Student Isolation: Register Student B -> must see 0 across everything
        reg_b = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Student Beta",
                "email": email_b,
                "password": "StrongPassword@123",
                "college": "Stanford",
                "branch": "IT",
                "graduation_year": 2027,
                "target_role": "Full Stack Engineer",
            },
        )
        assert reg_b.status_code == 201
        headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

        dash_b = client.get("/api/v1/dashboard", headers=headers_b).json()
        assert dash_b["coding_performance"]["total_solved"] == 0
        assert dash_b["xp_summary"]["xp_points"] == 0
        assert dash_b["xp_summary"]["recent_history"] == []
        assert dash_b["streak_summary"]["current_streak"] == 0
        assert dash_b["weekly_tests"]["completed_count"] == 0
        assert dash_b["weak_topics"] == []

        # 9. Preserved Gemini AI Mentor check for Student A
        sess = client.post(
            "/api/v1/mentor/sessions",
            headers=headers_a,
            json={"title": "Dashboard Upgrade AI Check"},
        ).json()
        ai_res = client.post(
            f"/api/v1/mentor/sessions/{sess['id']}/messages",
            headers=headers_a,
            json={"content": "How many unique coding problems have I solved so far?"},
        )
        assert ai_res.status_code == 200, ai_res.text
        assert "gemini" in ai_res.json()["assistant_message"]["model_used"].lower()


if __name__ == "__main__":
    test_level_tiers_and_consecutive_streak_logic()
    test_legacy_fake_count_fixed_and_full_dashboard_upgrade()
    print("ALL DASHBOARD, XP, STREAKS, GAMES, WEEKLY & ISOLATION TESTS PASSED")
