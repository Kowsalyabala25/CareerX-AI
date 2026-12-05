from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.ai import AISkillRoadmap
from app.models.user import User
from app.schemas.stage3 import AISkillRoadmapOut
from app.services.ai_context import (
    build_student_ai_context,
    format_student_context_prompt,
)
from app.services.llm_client import (
    LLMConfigurationError,
    LLMProviderError,
    generate_llm_response,
    parse_llm_json,
)

router = APIRouter(prefix="/skills", tags=["AI Skill Gap Analysis"])


@router.get("/ai-roadmap/latest", response_model=AISkillRoadmapOut | None)
def get_latest_ai_roadmap(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AISkillRoadmapOut | None:
    roadmap = (
        db.query(AISkillRoadmap)
        .filter(AISkillRoadmap.user_id == current_user.id)
        .order_by(AISkillRoadmap.created_at.desc())
        .first()
    )
    return AISkillRoadmapOut.model_validate(roadmap) if roadmap else None


@router.post("/ai-roadmap/generate", response_model=AISkillRoadmapOut)
async def generate_ai_skill_roadmap(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AISkillRoadmapOut:
    """Analyze student coding, aptitude, and mistake logs with an LLM to build a learning roadmap."""
    student_ctx = build_student_ai_context(db, current_user)
    prompt = (
        "Analyze the student's coding submissions, aptitude/quiz/topic-assessment performance, weak topics, "
        "repeated mistakes, and target role below. Produce a concise, actionable skill-gap diagnosis "
        "and a 3-phase personalized learning roadmap.\n"
        "STRICT DATA INTEGRITY RULE: Ground every metric you cite strictly in STUDENT DATA CONTEXT. "
        "Never invent student marks, question attempts, scores, or solved problems; if the student has 0 attempts "
        "or empty history, state explicitly that no baseline attempts exist yet and propose diagnostic starting steps.\n\n"
        "Respond strictly as valid JSON matching this exact schema:\n"
        "{\n"
        '  "executive_summary": "2-3 sentence diagnosis referencing actual student metrics",\n'
        '  "weak_topics_analysis": [\n'
        '    {"topic": "string", "root_cause": "string", "priority": "High|Medium|Low", "target_accuracy": "e.g. 85%"}\n'
        "  ],\n"
        '  "improvement_areas": ["string", "string", "string"],\n'
        '  "roadmap_phases": [\n'
        "    {\n"
        '      "phase": "Phase 1: Foundation & Mistake Remediation",\n'
        '      "duration": "Week 1-2",\n'
        '      "focus_topics": ["string"],\n'
        '      "milestones": ["string"],\n'
        '      "recommended_practice": "string"\n'
        "    }\n"
        "  ]\n"
        "}\n\n"
        f"STUDENT DATA CONTEXT:\n{format_student_context_prompt(student_ctx)}"
    )

    try:
        llm_res = await generate_llm_response(
            [
                {
                    "role": "system",
                    "content": "You are an AI Skill Gap Analyst for CareerX AI. Output valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            json_mode=True,
        )
        parsed = parse_llm_json(llm_res.content)
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except LLMProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    roadmap = AISkillRoadmap(
        user_id=current_user.id,
        executive_summary=str(parsed.get("executive_summary", "")),
        weak_topics_analysis=list(parsed.get("weak_topics_analysis") or []),
        improvement_areas=[str(x) for x in (parsed.get("improvement_areas") or [])],
        roadmap_phases=list(parsed.get("roadmap_phases") or []),
        model_used=f"{llm_res.provider}:{llm_res.model}",
    )
    db.add(roadmap)
    db.commit()
    db.refresh(roadmap)
    return AISkillRoadmapOut.model_validate(roadmap)
