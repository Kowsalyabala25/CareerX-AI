"""Verification suite for the CareerX AI Major Upgrade:
1. Real DB counts (>= 50 Java MCQs, >= 50 DSA MCQs, >= 50 Aptitude MCQs, >= 50 Coding problems, no duplicates)
2. Zero-progress new student baseline & DEMO account labeling
3. Topic-wise assessments across Java, DSA, and Aptitude (hidden answers pre-submit, mark-for-review, accurate grading, history)
4. Multi-language coding evaluation on newly seeded DSA problems
5. Real DB-backed full analytics
6. Personalized live Gemini AI Mentor grounded in real DB records
"""
import uuid
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.main import app
from app.models.assessment import QuestionBankItem
from app.models.coding import CodingProblem


def test_major_upgrade_end_to_end():
    unique_email = f"zero_verify_{uuid.uuid4().hex[:8]}@careerx.ai"

    with TestClient(app) as client:
        # 1. Verify Demo user is explicitly labeled DEMO
        demo_login = client.post(
            "/api/v1/auth/login",
            json={"email": "student@careerx.ai", "password": "CareerX@2026"},
        )
        assert demo_login.status_code == 200, demo_login.text
        demo_user = demo_login.json()["user"]
        assert demo_user["is_demo"] is True
        assert "DEMO" in demo_user["full_name"]

        # 2. Verify Question Bank & Coding Problem DB counts + deduplication
        db = SessionLocal()
        try:
            java_count = db.query(QuestionBankItem).filter(QuestionBankItem.category == "Java").count()
            dsa_mcq_count = db.query(QuestionBankItem).filter(QuestionBankItem.category == "DSA").count()
            apt_count = db.query(QuestionBankItem).filter(QuestionBankItem.category == "Aptitude").count()
            coding_count = db.query(CodingProblem).count()
            uids = [row[0] for row in db.query(QuestionBankItem.uid).all()]
            slugs = [row[0] for row in db.query(CodingProblem.slug).all()]

            assert java_count >= 50, f"Expected >= 50 Java MCQs, found {java_count}"
            assert dsa_mcq_count >= 50, f"Expected >= 50 DSA MCQs, found {dsa_mcq_count}"
            assert apt_count >= 50, f"Expected >= 50 Aptitude MCQs, found {apt_count}"
            assert coding_count >= 50, f"Expected >= 50 Coding problems, found {coding_count}"
            assert len(uids) == len(set(uids)), "Duplicate QuestionBankItem uids detected!"
            assert len(slugs) == len(set(slugs)), "Duplicate CodingProblem slugs detected!"
        finally:
            db.close()

        # 3. Register brand-new student -> verify ZERO progress across Dashboard & Analytics
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Fresh Student",
                "email": unique_email,
                "password": "StrongPassword@123",
                "college": "CareerX Institute",
                "branch": "CSE",
                "graduation_year": 2027,
                "target_role": "Backend Engineer",
            },
        )
        assert reg.status_code == 201, reg.text
        reg_user = reg.json()["user"]
        assert reg_user["is_demo"] is False
        headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        dash_res = client.get("/api/v1/dashboard", headers=headers)
        assert dash_res.status_code == 200, dash_res.text
        dash = dash_res.json()
        assert dash["readiness"]["overall_score"] == 0.0
        assert dash["readiness"]["streak_days"] == 0
        assert dash["coding_performance"]["total_solved"] == 0
        assert dash["coding_performance"]["score"] == 0.0
        assert dash["aptitude_performance"]["tests_taken"] == 0
        assert dash["aptitude_performance"]["quant_percent"] == 0.0
        assert dash["weak_topics"] == []
        assert dash["performance_trend"] == []
        assert dash["daily_tasks"] == []

        analytics_zero = client.get("/api/v1/personalized/full-analytics", headers=headers)
        assert analytics_zero.status_code == 200, analytics_zero.text
        az = analytics_zero.json()
        assert az["daily_activity"]["xp_points"] == 0
        assert az["question_stats"]["total_questions_attempted"] == 0
        assert az["question_stats"]["correct_answers"] == 0
        assert az["question_stats"]["incorrect_answers"] == 0
        assert az["topic_wise_accuracy"] == []
        assert az["assessment_scores"] == []

        # 4. Assessment Catalog & Topic-Wise Assessments (Java, DSA, Aptitude)
        cat_res = client.get("/api/v1/assessments/catalog", headers=headers)
        assert cat_res.status_code == 200, cat_res.text
        cat = cat_res.json()
        assert cat["total_questions"] >= 150
        assert cat["category_counts"]["Java"] >= 50
        assert cat["category_counts"]["DSA"] >= 50
        assert cat["category_counts"]["Aptitude"] >= 50
        assert len(cat["topics"]) >= 13

        for target_cat, target_topic in [
            ("Java", "Methods & OOP"),
            ("DSA", "Arrays"),
            ("Aptitude", "Quantitative Aptitude"),
        ]:
            start_res = client.post(
                "/api/v1/assessments/start",
                headers=headers,
                json={
                    "category": target_cat,
                    "topic": target_topic,
                    "difficulty": "all",
                    "question_count": 5,
                    "duration_minutes": 10,
                },
            )
            assert start_res.status_code == 201, start_res.text
            session = start_res.json()
            assert len(session["questions"]) == 5

            # Ensure answers and explanations are NEVER leaked prior to submission
            for q in session["questions"]:
                assert "correct_option_index" not in q
                assert "explanation" not in q

            # Mark first question for review and save selection via PATCH /progress
            first_item = session["questions"][0]
            prog_res = client.patch(
                f"/api/v1/assessments/{session['id']}/progress",
                headers=headers,
                json={
                    "item_id": first_item["item_id"],
                    "selected_option_index": 0,
                    "marked_for_review": True,
                },
            )
            assert prog_res.status_code == 204, prog_res.text

            submit_res = client.post(
                f"/api/v1/assessments/{session['id']}/submit",
                headers=headers,
                json={
                    "answers": [
                        {
                            "item_id": q["item_id"],
                            "selected_option_index": 0,
                            "marked_for_review": idx == 0,
                        }
                        for idx, q in enumerate(session["questions"])
                    ],
                    "time_taken_seconds": 120,
                    "timed_out": False,
                },
            )
            assert submit_res.status_code == 200, submit_res.text
            sub_data = submit_res.json()
            assert sub_data["question_count"] == 5
            assert (
                sub_data["correct_count"] + sub_data["incorrect_count"] + sub_data["unanswered_count"]
                == 5
            )
            assert len(sub_data["review"]) == 5
            assert sub_data["review"][0]["marked_for_review"] is True
            assert all(len(r["explanation"]) > 10 for r in sub_data["review"])

        hist_res = client.get("/api/v1/assessments/history", headers=headers)
        assert hist_res.status_code == 200, hist_res.text
        assert len(hist_res.json()) == 3

        # 5. Coding Practice: verify 50+ problems & subtopic filtering + real evaluation on a new problem
        probs_res = client.get("/api/v1/coding/problems", headers=headers)
        assert probs_res.status_code == 200, probs_res.text
        probs = probs_res.json()
        assert len(probs) >= 50
        assert all("subtopic" in p and p["subtopic"] for p in probs)

        second_largest_code = (
            "n = int(input().strip())\n"
            "nums = sorted(set(map(int, input().split())), reverse=True)\n"
            "print(nums[1] if len(nums) >= 2 else -1)\n"
        )
        code_sub = client.post(
            "/api/v1/coding/problems/second-largest-distinct/submit",
            headers=headers,
            json={
                "language": "python",
                "source_code": second_largest_code,
                "time_taken_seconds": 40,
            },
        )
        assert code_sub.status_code == 200, code_sub.text
        assert code_sub.json()["is_accepted"] is True, code_sub.json()

        java_two_sum = (
            "import java.util.*;\n"
            "public class Main {\n"
            "    public static void main(String[] args) {\n"
            "        Scanner sc = new Scanner(System.in);\n"
            "        int n = sc.nextInt();\n"
            "        int[] a = new int[n];\n"
            "        for (int i = 0; i < n; i++) a[i] = sc.nextInt();\n"
            "        int target = sc.nextInt();\n"
            "        Map<Integer, Integer> m = new HashMap<>();\n"
            "        for (int i = 0; i < n; i++) {\n"
            "            if (m.containsKey(target - a[i])) {\n"
            "                System.out.println(m.get(target - a[i]) + \" \" + i);\n"
            "                return;\n"
            "            }\n"
            "            m.put(a[i], i);\n"
            "        }\n"
            "    }\n"
            "}\n"
        )
        java_sub = client.post(
            "/api/v1/coding/problems/two-sum-indices/submit",
            headers=headers,
            json={
                "language": "java",
                "source_code": java_two_sum,
                "time_taken_seconds": 30,
            },
        )
        assert java_sub.status_code == 200, java_sub.text
        assert java_sub.json()["is_accepted"] is True, java_sub.json()

        cpp_second_largest = (
            "#include <iostream>\n"
            "#include <vector>\n"
            "#include <algorithm>\n"
            "using namespace std;\n"
            "int main() {\n"
            "    int n; cin >> n;\n"
            "    vector<int> a(n);\n"
            "    for (int i = 0; i < n; i++) cin >> a[i];\n"
            "    sort(a.begin(), a.end(), greater<int>());\n"
            "    a.erase(unique(a.begin(), a.end()), a.end());\n"
            "    cout << (a.size() >= 2 ? a[1] : -1) << endl;\n"
            "    return 0;\n"
            "}\n"
        )
        cpp_sub = client.post(
            "/api/v1/coding/problems/second-largest-distinct/submit",
            headers=headers,
            json={
                "language": "cpp",
                "source_code": cpp_second_largest,
                "time_taken_seconds": 35,
            },
        )
        assert cpp_sub.status_code == 200, cpp_sub.text
        assert cpp_sub.json()["is_accepted"] is True, cpp_sub.json()

        # 6. Verify Real DB-Backed Full Analytics updated accurately
        analytics_after = client.get("/api/v1/personalized/full-analytics", headers=headers)
        assert analytics_after.status_code == 200, analytics_after.text
        aa = analytics_after.json()
        assert aa["question_stats"]["total_questions_attempted"] == 18
        assert (
            aa["question_stats"]["correct_answers"] + aa["question_stats"]["incorrect_answers"]
            == 18
        )
        assert len(aa["assessment_scores"]) == 3
        assert len(aa["topic_wise_accuracy"]) >= 3
        assert aa["coding_stats"]["unique_solved"] == 2
        assert aa["coding_stats"]["total_problems"] >= 50
        assert aa["placement_readiness"]["overall_score"] > 0.0

        # 7. AI Career Mentor with real DB context (live Gemini API call)
        sess_res = client.post(
            "/api/v1/mentor/sessions",
            headers=headers,
            json={"title": "Major Upgrade Verification"},
        )
        assert sess_res.status_code == 201, sess_res.text
        sess_id = sess_res.json()["id"]

        mentor_res = client.post(
            f"/api/v1/mentor/sessions/{sess_id}/messages",
            headers=headers,
            json={
                "content": (
                    "Summarize my current assessment attempts and coding solved count strictly from my profile."
                )
            },
        )
        assert mentor_res.status_code == 200, mentor_res.text
        mentor_data = mentor_res.json()
        assert "assistant_message" in mentor_data
        assert len(mentor_data["assistant_message"]["content"]) > 30
        assert "gemini" in mentor_data["assistant_message"]["model_used"].lower()


if __name__ == "__main__":
    test_major_upgrade_end_to_end()
    print("ALL MAJOR UPGRADE E2E TESTS PASSED")
