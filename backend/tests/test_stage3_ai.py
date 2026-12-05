"""Stage 3 AI integration tests: configuration errors, upstream error handling, context injection, persistence, and GitHub verification."""
import json
import uuid
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app
from app.services.llm_client import (
    LLMProviderError,
    LLMResponse,
    generate_llm_response,
    resolve_llm_config,
)
from app.services.github_verifier import verify_or_find_github_repo


def _register_test_user(client: TestClient) -> dict[str, str]:
    email = f"ai_test_{uuid.uuid4().hex[:8]}@careerx.ai"
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "AI Test Student",
            "email": email,
            "password": "StrongPassword@123",
            "college": "CareerX Institute",
            "branch": "CSE",
            "graduation_year": 2027,
            "target_role": "Backend Engineer",
        },
    )
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_unconfigured_llm_returns_503_and_no_fake_responses():
    from app.services.llm_client import LLMConfigurationError

    unconfigured_cfg = Settings(
        _env_file=None,
        llm_provider="auto",
        llm_api_key="",
        gemini_api_key="",
        openai_api_key="",
        groq_api_key="",
        openrouter_api_key="",
        llm_base_url="",
    )

    with (
        patch("app.services.llm_client.get_settings", return_value=unconfigured_cfg),
        TestClient(app) as client,
    ):
        headers = _register_test_user(client)

        status_resp = client.get("/api/v1/mentor/status", headers=headers)
        assert status_resp.status_code == 200
        assert status_resp.json()["configured"] is False

        sess = client.post("/api/v1/mentor/sessions", headers=headers, json={"title": "Test"})
        assert sess.status_code == 201
        sess_id = sess.json()["id"]

        msg_resp = client.post(
            f"/api/v1/mentor/sessions/{sess_id}/messages",
            headers=headers,
            json={"content": "What should I study next?"},
        )
        assert msg_resp.status_code == 503
        assert "No LLM API key is configured" in msg_resp.json()["detail"]

        roadmap_resp = client.post("/api/v1/skills/ai-roadmap/generate", headers=headers)
        assert roadmap_resp.status_code == 503

        iv_resp = client.post(
            "/api/v1/interviews",
            headers=headers,
            json={"interview_type": "python", "difficulty": "intermediate", "total_questions": 2},
        )
        assert iv_resp.status_code == 503

        proj_resp = client.post(
            "/api/v1/projects/recommend",
            headers=headers,
            json={"skills": "Python, FastAPI", "interests": "Backend", "experience_level": "intermediate"},
        )
        assert proj_resp.status_code == 503


def test_upstream_llm_error_returns_502():
    with TestClient(app) as client:
        headers = _register_test_user(client)
        sess = client.post("/api/v1/mentor/sessions", headers=headers, json={"title": "Err Test"}).json()

        with patch(
            "app.api.v1.mentor.generate_llm_response",
            new=AsyncMock(side_effect=LLMProviderError("Gemini API error (429): Quota exceeded")),
        ):
            resp = client.post(
                f"/api/v1/mentor/sessions/{sess['id']}/messages",
                headers=headers,
                json={"content": "Hello mentor"},
            )
            assert resp.status_code == 502
            assert "429" in resp.json()["detail"]

        # Verify failed turn did not corrupt conversation history
        loaded = client.get(f"/api/v1/mentor/sessions/{sess['id']}", headers=headers)
        assert loaded.status_code == 200
        assert len(loaded.json()["messages"]) == 0


def test_ai_modules_end_to_end_with_context_and_github_verification():
    captured_mentor_prompts = []

    async def fake_mentor_llm(messages, **_kwargs):
        captured_mentor_prompts.append(messages)
        return LLMResponse(
            content="Focus on Dynamic Programming and DBMS Indexing given your Backend Engineer goal.",
            model="gemini-2.0-flash",
            provider="gemini",
        )

    async def fake_roadmap_llm(messages, **_kwargs):
        return LLMResponse(
            content=json.dumps({
                "executive_summary": "Strong foundation in coding; prioritize DP and DBMS.",
                "weak_topics_analysis": [
                    {
                        "topic": "Dynamic Programming",
                        "root_cause": "State transition edge cases",
                        "priority": "High",
                        "target_accuracy": "85%",
                    }
                ],
                "improvement_areas": ["DP Tabulation", "SQL Indexing"],
                "roadmap_phases": [
                    {
                        "phase": "Phase 1: Core Remediation",
                        "duration": "Week 1-2",
                        "focus_topics": ["Dynamic Programming"],
                        "milestones": ["Solve 8 1D/2D DP problems"],
                        "recommended_practice": "Coin Change & Kadane variations",
                    }
                ],
            }),
            model="gemini-2.0-flash",
            provider="gemini",
        )

    iv_calls = {"count": 0}

    async def fake_interview_llm(messages, **_kwargs):
        iv_calls["count"] += 1
        if iv_calls["count"] == 1:
            return LLMResponse(
                content=json.dumps({
                    "question": "Explain how HashMap handles collisions in Java 8+.",
                    "focus_topic": "Java Collections",
                }),
                model="gemini-2.0-flash",
                provider="gemini",
            )
        if iv_calls["count"] == 2:
            return LLMResponse(
                content=json.dumps({
                    "technical_score": 84,
                    "communication_score": 80,
                    "technical_feedback": "Accurate explanation of chaining and balanced treeify threshold.",
                    "communication_feedback": "Clear structure; mention load factor explicitly.",
                    "ideal_answer_points": ["Bucket array + LinkedList", "TreeNode conversion at 8", "Load factor 0.75"],
                    "next_question": "What is the difference between synchronized and ReentrantLock?",
                    "next_focus_topic": "Java Concurrency",
                }),
                model="gemini-2.0-flash",
                provider="gemini",
            )
        return LLMResponse(
            content=json.dumps({
                "technical_score": 88,
                "communication_score": 86,
                "technical_feedback": "Strong grasp of fairness, tryLock, and condition variables.",
                "communication_feedback": "Concise and well-paced answer.",
                "ideal_answer_points": ["Explicit lock/unlock", "Interruptible acquisition", "Fairness policy"],
                "final_report": {
                    "summary": "Solid Java engineering depth with clear communication.",
                    "strengths": ["Collections internals", "Concurrency primitives"],
                    "improvements": ["State exact complexity bounds upfront"],
                    "next_steps": ["Practice 2 multi-threaded producer-consumer problems"],
                },
            }),
            model="gemini-2.0-flash",
            provider="gemini",
        )

    async def fake_project_llm(messages, **_kwargs):
        return LLMResponse(
            content=json.dumps({
                "projects": [
                    {
                        "title": "Distributed Task Queue Engine",
                        "problem_statement": "Build a fault-tolerant job scheduler with retries and worker telemetry.",
                        "technologies": ["Python", "FastAPI", "PostgreSQL", "Redis"],
                        "features": ["Idempotent retries", "Dead-letter queue", "Live worker dashboard"],
                        "difficulty": "intermediate",
                        "development_roadmap": ["Design schema", "Build worker loop", "Add telemetry UI"],
                        "github_search_query": "fastapi celery task queue",
                        "candidate_github_url": "https://github.com/fastapi/fastapi",
                    }
                ]
            }),
            model="gemini-2.0-flash",
            provider="gemini",
        )

    with TestClient(app) as client:
        headers = _register_test_user(client)

        # 1. AI Career Mentor with real student context injection
        sess = client.post("/api/v1/mentor/sessions", headers=headers, json={}).json()
        with patch("app.api.v1.mentor.generate_llm_response", new=fake_mentor_llm):
            reply = client.post(
                f"/api/v1/mentor/sessions/{sess['id']}/messages",
                headers=headers,
                json={"content": "What should I study next?"},
            )
            assert reply.status_code == 200, reply.text
            assert "Dynamic Programming" in reply.json()["assistant_message"]["content"]
            system_prompt = captured_mentor_prompts[0][0]["content"]
            assert "Backend Engineer" in system_prompt
            assert "readiness_scores" in system_prompt

        # 2. AI Skill Gap Roadmap
        with patch("app.api.v1.ai_skills.generate_llm_response", new=fake_roadmap_llm):
            rm = client.post("/api/v1/skills/ai-roadmap/generate", headers=headers)
            assert rm.status_code == 200, rm.text
            assert len(rm.json()["roadmap_phases"]) == 1
        latest_rm = client.get("/api/v1/skills/ai-roadmap/latest", headers=headers)
        assert latest_rm.status_code == 200
        assert latest_rm.json()["id"] == rm.json()["id"]

        # 3. AI Mock Interview (2 dynamic turns + performance report)
        with patch("app.api.v1.interviews.generate_llm_response", new=fake_interview_llm):
            iv = client.post(
                "/api/v1/interviews",
                headers=headers,
                json={"interview_type": "java", "difficulty": "intermediate", "total_questions": 2},
            )
            assert iv.status_code == 201, iv.text
            iv_id = iv.json()["id"]

            turn1 = client.post(
                f"/api/v1/interviews/{iv_id}/answer",
                headers=headers,
                json={"answer": "HashMap uses an array of buckets and converts linked lists to red-black trees at threshold 8."},
            )
            assert turn1.status_code == 200, turn1.text
            assert turn1.json()["status"] == "in_progress"
            assert len(turn1.json()["turns"]) == 2

            turn2 = client.post(
                f"/api/v1/interviews/{iv_id}/answer",
                headers=headers,
                json={"answer": "ReentrantLock supports tryLock, interruptible locks, and optional fairness unlike synchronized."},
            )
            assert turn2.status_code == 200, turn2.text
            final_data = turn2.json()
            assert final_data["status"] == "completed"
            assert final_data["overall_score"] > 80
            assert final_data["final_report"]["summary"] != ""

        # 4. AI Project Recommendations + live GitHub API verification
        with patch("app.api.v1.projects.generate_llm_response", new=fake_project_llm):
            proj = client.post(
                "/api/v1/projects/recommend",
                headers=headers,
                json={
                    "skills": "Python, FastAPI, PostgreSQL",
                    "interests": "Distributed Systems",
                    "experience_level": "intermediate",
                },
            )
            assert proj.status_code == 200, proj.text
            item = proj.json()[0]
            assert item["title"] == "Distributed Task Queue Engine"
            assert item["github_verified"] is True
            assert item["github_url"].startswith("https://github.com/")
            assert item["github_stars"] > 1000


def test_gemini_config_resolution_and_invalid_key_error():
    import asyncio

    cfg = Settings(llm_provider="gemini", gemini_api_key="AIzaInvalidTestKeyForVerificationOnly")
    resolved = resolve_llm_config(cfg)
    assert resolved.provider == "gemini"
    assert resolved.model == "gemini-3.5-flash-lite"

    # Real HTTP call to Google Gemini API with an invalid test key verifies transport + error surfacing
    try:
        asyncio.run(
            generate_llm_response(
                [{"role": "user", "content": "Hello"}],
                settings=cfg,
            )
        )
        raise AssertionError("Expected LLMProviderError for invalid Gemini API key")
    except LLMProviderError as exc:
        assert "Gemini API error" in str(exc)


if __name__ == "__main__":
    test_unconfigured_llm_returns_503_and_no_fake_responses()
    test_upstream_llm_error_returns_502()
    test_gemini_config_resolution_and_invalid_key_error()
    test_ai_modules_end_to_end_with_context_and_github_verification()
    print("ALL STAGE 3 AI TESTS PASSED")
