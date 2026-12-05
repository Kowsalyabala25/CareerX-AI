"""End-to-end verification tests for Stage 1 & Stage 2 CareerX AI modules."""
import uuid
from fastapi.testclient import TestClient

from app.main import app


def test_full_stage2_platform_flow():
    unique_email = f"verify_{uuid.uuid4().hex[:8]}@careerx.ai"

    with TestClient(app) as client:
        # 1. Health & Register new student
        assert client.get("/health").status_code == 200
        reg_resp = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Verification Student",
                "email": unique_email,
                "password": "StrongPassword@123",
                "college": "CareerX Tech",
                "branch": "CSE",
                "graduation_year": 2027,
                "target_role": "Software Development Engineer",
            },
        )
        assert reg_resp.status_code == 201, reg_resp.text
        token = reg_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 2. Dashboard (Stage 1 intact)
        dash = client.get("/api/v1/dashboard", headers=headers)
        assert dash.status_code == 200
        assert dash.json()["student_name"] == "Verification Student"

        # 3. Coding Practice: list, detail, run Python, submit wrong + submit accepted (Python & C++)
        probs = client.get("/api/v1/coding/problems", headers=headers)
        assert probs.status_code == 200
        assert len(probs.json()) >= 6

        detail = client.get("/api/v1/coding/problems/two-sum-indices", headers=headers)
        assert detail.status_code == 200
        assert set(detail.json()["starter_code"].keys()) == {"python", "java", "c", "cpp"}

        # Submit wrong answer first -> verify real failure + mistake logging
        wrong_sub = client.post(
            "/api/v1/coding/problems/two-sum-indices/submit",
            headers=headers,
            json={
                "language": "python",
                "source_code": "print('999 999')",
                "time_taken_seconds": 30,
            },
        )
        assert wrong_sub.status_code == 200, wrong_sub.text
        assert wrong_sub.json()["is_accepted"] is False
        assert wrong_sub.json()["accuracy_percent"] == 0.0

        # Submit valid Python solution -> verify all 4 test cases pass
        py_solution = (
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
        ok_sub = client.post(
            "/api/v1/coding/problems/two-sum-indices/submit",
            headers=headers,
            json={
                "language": "python",
                "source_code": py_solution,
                "time_taken_seconds": 45,
            },
        )
        assert ok_sub.status_code == 200, ok_sub.text
        ok_data = ok_sub.json()
        assert ok_data["is_accepted"] is True
        assert ok_data["passed_tests"] == ok_data["total_tests"]
        assert ok_data["accuracy_percent"] == 100.0
        assert "First Green Build" in ok_data["newly_unlocked_badges"]

        # Submit valid C solution on max-subarray-kadane to verify multi-language execution
        c_solution = (
            "#include <stdio.h>\n"
            "int main(void) {\n"
            "    int n; scanf(\"%d\", &n);\n"
            "    long long x, cur = 0, best = -1000000000LL;\n"
            "    for (int i = 0; i < n; i++) {\n"
            "        scanf(\"%lld\", &x);\n"
            "        cur = (i == 0 || cur + x < x) ? x : cur + x;\n"
            "        if (cur > best) best = cur;\n"
            "    }\n"
            "    printf(\"%lld\\n\", best);\n"
            "    return 0;\n"
            "}\n"
        )
        c_sub = client.post(
            "/api/v1/coding/problems/max-subarray-kadane/submit",
            headers=headers,
            json={
                "language": "c",
                "source_code": c_solution,
                "time_taken_seconds": 55,
            },
        )
        assert c_sub.status_code == 200, c_sub.text
        assert c_sub.json()["is_accepted"] is True, c_sub.json()
        assert "Polyglot Engineer" in c_sub.json()["newly_unlocked_badges"]

        subs_hist = client.get("/api/v1/coding/submissions", headers=headers)
        assert subs_hist.status_code == 200
        assert len(subs_hist.json()) == 3

        # 4. Quiz System: fetch quiz, submit answers, verify score + explanations + history
        quizzes = client.get("/api/v1/quizzes", headers=headers)
        assert quizzes.status_code == 200
        assert len(quizzes.json()) >= 4

        quiz_detail = client.get("/api/v1/quizzes/aptitude-quant-sprint", headers=headers)
        assert quiz_detail.status_code == 200
        q_items = quiz_detail.json()["questions"]
        assert len(q_items) == 5

        quiz_submit = client.post(
            "/api/v1/quizzes/aptitude-quant-sprint/submit",
            headers=headers,
            json={
                "answers": [
                    {"question_id": q["id"], "selected_option_index": 1}
                    for q in q_items
                ],
                "time_taken_seconds": 95,
                "timed_out": False,
            },
        )
        assert quiz_submit.status_code == 200, quiz_submit.text
        q_res = quiz_submit.json()
        assert q_res["total_questions"] == 5
        assert len(q_res["review"]) == 5
        assert q_res["score_percent"] == 80.0  # options [1,1,0,1,1] -> 4/5 correct when picking 1
        assert "Assessment Ace" in q_res["newly_unlocked_badges"]

        q_hist = client.get("/api/v1/quizzes/history/all", headers=headers)
        assert q_hist.status_code == 200
        assert len(q_hist.json()) == 1

        # 5. Gamified Learning: overview, find_output, debugging, leaderboard
        gam_ov = client.get("/api/v1/gamification/overview", headers=headers)
        assert gam_ov.status_code == 200
        assert len(gam_ov.json()["challenges"]) >= 8
        assert len(gam_ov.json()["leaderboard"]) >= 4

        out_res = client.post(
            "/api/v1/gamification/challenges/output-python-default-arg/submit",
            headers=headers,
            json={"selected_option_index": 1, "time_taken_seconds": 12},
        )
        assert out_res.status_code == 200, out_res.text
        assert out_res.json()["is_correct"] is True
        assert "Output Oracle" in out_res.json()["newly_unlocked_badges"]

        fixed_bs = (
            "n, k = map(int, input().split())\n"
            "arr = list(map(int, input().split()))\n"
            "low, high = 0, n - 1\n"
            "ans = -1\n"
            "while low <= high:\n"
            "    mid = (low + high) // 2\n"
            "    if arr[mid] == k:\n"
            "        ans = mid\n"
            "        break\n"
            "    elif arr[mid] < k:\n"
            "        low = mid + 1\n"
            "    else:\n"
            "        high = mid - 1\n"
            "print(ans)\n"
        )
        dbg_res = client.post(
            "/api/v1/gamification/challenges/debug-binary-search-bounds/submit",
            headers=headers,
            json={"source_code": fixed_bs, "time_taken_seconds": 35},
        )
        assert dbg_res.status_code == 200, dbg_res.text
        assert dbg_res.json()["is_correct"] is True
        assert "Bug Hunter" in dbg_res.json()["newly_unlocked_badges"]

        # 6. Personalized Learning: insights + generate daily plan
        insights = client.get("/api/v1/personalized/insights", headers=headers)
        assert insights.status_code == 200, insights.text
        ins_data = insights.json()
        assert ins_data["total_coding_submissions"] == 3
        assert ins_data["total_quiz_attempts"] == 1
        assert len(ins_data["repeated_mistakes"]) >= 1
        assert len(ins_data["topic_breakdown"]) >= 1
        assert len(ins_data["recommended_exercises"]) >= 1
        assert len(ins_data["performance_comparison"]) == 3

        plan = client.post("/api/v1/personalized/generate-plan", headers=headers)
        assert plan.status_code == 200, plan.text
        assert len(plan.json()) >= 1


if __name__ == "__main__":
    test_full_stage2_platform_flow()
    print("ALL STAGE 2 E2E TESTS PASSED")
