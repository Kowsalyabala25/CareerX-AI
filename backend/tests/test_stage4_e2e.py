"""Stage 4 E2E tests: Resume Builder & PDF, ATS PDF/DOCX Analyzer, Full Analytics, Admin RBAC & CRUD, and Security Validation."""
from io import BytesIO
import uuid
from unittest.mock import AsyncMock, patch
from docx import Document
from fastapi.testclient import TestClient

from app.main import app
from app.services.llm_client import LLMResponse


def test_stage4_resume_ats_analytics_admin_and_security():
    unique_email = f"stage4_{uuid.uuid4().hex[:8]}@careerx.ai"

    with TestClient(app) as client:
        # 1. Security: unauthenticated requests rejected with 401
        assert client.get("/api/v1/resume").status_code == 401
        assert client.get("/api/v1/admin/analytics").status_code == 401

        # 2. Register student & verify role='student'
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Stage Four Student",
                "email": unique_email,
                "password": "StrongPassword@123",
                "college": "CareerX University",
                "branch": "CSE",
                "graduation_year": 2027,
                "target_role": "Software Development Engineer",
            },
        )
        assert reg.status_code == 201, reg.text
        assert reg.json()["user"]["role"] == "student"
        student_headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        # 3. Security: student blocked from admin endpoints with 403 Forbidden
        assert client.get("/api/v1/admin/analytics", headers=student_headers).status_code == 403
        assert client.get("/api/v1/admin/students", headers=student_headers).status_code == 403

        # 4. Resume Builder: get, edit/save, AI summary, and real PDF download
        res_get = client.get("/api/v1/resume", headers=student_headers)
        assert res_get.status_code == 200
        doc = res_get.json()

        doc_payload = {
            "template_id": "classic_ats",
            "full_name": "Stage Four Student",
            "email": unique_email,
            "phone": "+91 9876543210",
            "location": "Bengaluru, IN",
            "linkedin_url": "https://linkedin.com/in/stage4",
            "github_url": "https://github.com/stage4",
            "portfolio_url": "",
            "headline": "Backend & Full Stack Engineer",
            "summary": "Built scalable FastAPI microservices and PostgreSQL pipelines reducing query latency by 35%.",
            "education": [
                {
                    "institution": "CareerX University",
                    "degree": "B.Tech Computer Science",
                    "year": "2027",
                    "grade": "8.9 CGPA",
                }
            ],
            "skills": ["Python", "FastAPI", "PostgreSQL", "React", "Docker", "SQL"],
            "projects": [
                {
                    "title": "CareerX Telemetry Engine",
                    "tech_stack": "Python, FastAPI, PostgreSQL",
                    "description": "Real-time placement readiness analytics pipeline.",
                    "highlights": ["Processed 10,000+ coding events with 99.9% uptime and 40% faster queries."],
                }
            ],
            "internships": [
                {
                    "company": "Acme Cloud",
                    "role": "Software Engineer Intern",
                    "duration": "May 2026 - Jul 2026",
                    "highlights": ["Optimized REST API caching reducing p95 latency by 45%."],
                }
            ],
            "certifications": ["AWS Certified Cloud Practitioner"],
            "achievements": ["Top 5% in University Coding League"],
        }
        res_save = client.put("/api/v1/resume", headers=student_headers, json=doc_payload)
        assert res_save.status_code == 200, res_save.text
        assert res_save.json()["template_id"] == "classic_ats"

        # AI Summary generation via configured LLM mock
        with patch(
            "app.api.v1.resume.generate_llm_response",
            new=AsyncMock(
                return_value=LLMResponse(
                    content="Results-driven Software Development Engineer skilled in Python, FastAPI, and PostgreSQL.",
                    model="gemini-2.0-flash",
                    provider="gemini",
                )
            ),
        ):
            sum_res = client.post(
                "/api/v1/resume/generate-summary",
                headers=student_headers,
                json={"target_role": "Backend Engineer", "skills": ["Python", "FastAPI"], "highlights": ""},
            )
            assert sum_res.status_code == 200, sum_res.text
            assert "Python" in sum_res.json()["summary"]

        # Real PDF export
        pdf_resp = client.get("/api/v1/resume/export-pdf", headers=student_headers)
        assert pdf_resp.status_code == 200
        assert pdf_resp.headers["content-type"] == "application/pdf"
        assert pdf_resp.content.startswith(b"%PDF-")
        pdf_bytes = pdf_resp.content

        # 5. ATS Analyzer: analyze real generated PDF + DOCX + invalid upload validation
        jd_text = (
            "Looking for a Software Development Engineer with strong Python, FastAPI, PostgreSQL, "
            "React, Docker, REST API, and System Design experience."
        )
        ats_pdf = client.post(
            "/api/v1/ats/analyze",
            headers=student_headers,
            files={"file": ("my_resume.pdf", pdf_bytes, "application/pdf")},
            data={"job_description": jd_text, "target_role": "Backend Engineer"},
        )
        assert ats_pdf.status_code == 200, ats_pdf.text
        ats_data = ats_pdf.json()
        assert ats_data["file_type"] == "pdf"
        assert ats_data["estimated_score"] > 50
        assert "python" in ats_data["matched_keywords"]
        assert "fastapi" in ats_data["matched_keywords"]

        # DOCX extraction test
        docx_buf = BytesIO()
        d = Document()
        d.add_heading("Stage Four Student", level=1)
        d.add_paragraph(f"Email: {unique_email} | Phone: +91 9876543210")
        d.add_paragraph("Summary: Backend Software Engineer experienced in Python, FastAPI, PostgreSQL, Docker.")
        d.add_paragraph("Skills: Python, FastAPI, PostgreSQL, React, Docker")
        d.add_paragraph("Projects: Built REST API platform serving 5000 users with 30% latency improvement.")
        d.add_paragraph("Education: B.Tech Computer Science, CareerX University 2027")
        d.save(docx_buf)

        ats_docx = client.post(
            "/api/v1/ats/analyze",
            headers=student_headers,
            files={
                "file": (
                    "resume.docx",
                    docx_buf.getvalue(),
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
            data={"job_description": jd_text, "target_role": "Backend Engineer"},
        )
        assert ats_docx.status_code == 200, ats_docx.text
        assert ats_docx.json()["file_type"] == "docx"

        # Invalid file extension rejection (400 Bad Request)
        bad_upload = client.post(
            "/api/v1/ats/analyze",
            headers=student_headers,
            files={"file": ("malicious.exe", b"MZ...", "application/octet-stream")},
            data={"job_description": jd_text, "target_role": "Backend Engineer"},
        )
        assert bad_upload.status_code == 400

        ats_hist = client.get("/api/v1/ats/history", headers=student_headers)
        assert ats_hist.status_code == 200
        assert len(ats_hist.json()) == 2

        # 6. Full Performance Analytics (8 database-backed pillars)
        full_an = client.get("/api/v1/personalized/full-analytics", headers=student_headers)
        assert full_an.status_code == 200, full_an.text
        an_json = full_an.json()
        for key in (
            "placement_readiness",
            "coding_stats",
            "quiz_performance",
            "weakest_topics",
            "learning_progress",
            "interview_scores",
            "daily_activity",
            "skill_improvement",
            "readiness_trend",
        ):
            assert key in an_json

        # 7. Admin Login & Admin CRUD (Students, Questions, Quizzes, Learning Content, Platform Analytics)
        admin_login = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@careerx.ai", "password": "AdminX@2026"},
        )
        assert admin_login.status_code == 200, admin_login.text
        assert admin_login.json()["user"]["role"] == "admin"
        admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

        plat = client.get("/api/v1/admin/analytics", headers=admin_headers)
        assert plat.status_code == 200
        assert plat.json()["total_students"] >= 1

        students_resp = client.get("/api/v1/admin/students", headers=admin_headers)
        assert students_resp.status_code == 200
        target_student = next(s for s in students_resp.json() if s["email"] == unique_email)

        suspend_resp = client.patch(
            f"/api/v1/admin/students/{target_student['id']}",
            headers=admin_headers,
            json={"is_active": False},
        )
        assert suspend_resp.status_code == 200
        assert suspend_resp.json()["is_active"] is False

        # Re-activate student
        reactivate_resp = client.patch(
            f"/api/v1/admin/students/{target_student['id']}",
            headers=admin_headers,
            json={"is_active": True},
        )
        assert reactivate_resp.status_code == 200
        assert reactivate_resp.json()["is_active"] is True

        # Admin Question Create & Delete
        q_slug = f"admin-q-{uuid.uuid4().hex[:6]}"
        q_create = client.post(
            "/api/v1/admin/questions",
            headers=admin_headers,
            json={
                "slug": q_slug,
                "title": "Admin Test Array Sum",
                "difficulty": "beginner",
                "topic": "Arrays",
                "description": "Compute sum of n integers.",
                "xp_reward": 40,
                "sample_input": "3\n1 2 3\n",
                "sample_expected": "6",
            },
        )
        assert q_create.status_code == 201, q_create.text
        q_id = q_create.json()["id"]
        assert client.delete(f"/api/v1/admin/questions/{q_id}", headers=admin_headers).status_code == 204

        # Admin Quiz Create & Delete
        qz_slug = f"admin-qz-{uuid.uuid4().hex[:6]}"
        qz_create = client.post(
            "/api/v1/admin/quizzes",
            headers=admin_headers,
            json={
                "slug": qz_slug,
                "title": "Admin Quick Check",
                "category": "technical",
                "topic": "HTTP",
                "difficulty": "beginner",
                "duration_minutes": 5,
                "description": "Quick HTTP test",
                "xp_reward": 30,
                "questions": [
                    {
                        "prompt": "Which HTTP method is idempotent?",
                        "options": ["POST", "PUT", "CONNECT"],
                        "correct_option_index": 1,
                        "explanation": "PUT replaces a resource idempotently.",
                        "topic": "HTTP",
                    }
                ],
            },
        )
        assert qz_create.status_code == 201, qz_create.text
        assert client.delete(f"/api/v1/admin/quizzes/{qz_create.json()['id']}", headers=admin_headers).status_code == 204

        # Admin Learning Content Create & Delete
        ch_slug = f"admin-ch-{uuid.uuid4().hex[:6]}"
        ch_create = client.post(
            "/api/v1/admin/content",
            headers=admin_headers,
            json={
                "slug": ch_slug,
                "title": "Admin Power Output Check",
                "challenge_type": "find_output",
                "language": "python",
                "difficulty": "beginner",
                "topic": "Python",
                "prompt": "What does print(2 ** 3) output?",
                "code_snippet": "print(2 ** 3)",
                "options": ["6", "8"],
                "correct_option_index": 1,
                "explanation": "2 cubed is 8.",
                "xp_reward": 30,
            },
        )
        assert ch_create.status_code == 201, ch_create.text
        assert client.delete(f"/api/v1/admin/content/{ch_create.json()['id']}", headers=admin_headers).status_code == 204


if __name__ == "__main__":
    test_stage4_resume_ats_analytics_admin_and_security()
    print("ALL STAGE 4 E2E TESTS PASSED")
