from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.ai import ProjectRecommendation
from app.models.user import StudentProfile, User
from app.schemas.stage3 import ProjectRecommendationOut, ProjectRecommendRequest
from app.services.ai_context import (
    build_student_ai_context,
    format_student_context_prompt,
)
from app.services.github_verifier import verify_or_find_github_repo
from app.services.llm_client import (
    LLMConfigurationError,
    LLMProviderError,
    generate_llm_response,
    parse_llm_json,
)

router = APIRouter(prefix="/projects", tags=["AI Project Recommendations"])


@router.get("", response_model=list[ProjectRecommendationOut])
def list_project_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProjectRecommendationOut]:
    items = (
        db.query(ProjectRecommendation)
        .filter(ProjectRecommendation.user_id == current_user.id)
        .order_by(ProjectRecommendation.created_at.desc(), ProjectRecommendation.id.desc())
        .limit(12)
        .all()
    )
    return [ProjectRecommendationOut.model_validate(item) for item in items]


@router.post("/recommend", response_model=list[ProjectRecommendationOut])
async def generate_project_recommendations(
    payload: ProjectRecommendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProjectRecommendationOut]:
    """Generate personalized project blueprints via LLM and verify GitHub references live."""
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )
    career_goal = (
        payload.career_goal.strip()
        or (profile.target_role if profile else "Software Development Engineer")
    )
    student_ctx = build_student_ai_context(db, current_user)

    prompt = (
        "Recommend 3 portfolio-grade software engineering projects tailored to this student.\n"
        f"Declared Skills: {payload.skills}\n"
        f"Interests: {payload.interests}\n"
        f"Experience Level: {payload.experience_level}\n"
        f"Career Goal: {career_goal}\n\n"
        "Respond strictly as JSON:\n"
        "{\n"
        '  "projects": [\n'
        "    {\n"
        '      "title": "Project Title",\n'
        '      "problem_statement": "Clear real-world problem and target user value",\n'
        '      "technologies": ["Tech 1", "Tech 2"],\n'
        '      "features": ["Feature 1", "Feature 2", "Feature 3"],\n'
        '      "difficulty": "beginner|intermediate|advanced",\n'
        '      "development_roadmap": ["Milestone 1", "Milestone 2", "Milestone 3", "Milestone 4"],\n'
        '      "github_search_query": "concise keyword query to find a real open-source reference on GitHub",\n'
        '      "candidate_github_url": "optional well-known https://github.com/owner/repo if certain"\n'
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
                    "content": "You are an AI Engineering Project Advisor. Return valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.45,
            json_mode=True,
        )
        parsed = parse_llm_json(llm_res.content)
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except LLMProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    raw_projects = parsed.get("projects") or []
    if not isinstance(raw_projects, list) or len(raw_projects) == 0:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="LLM did not return any structured project recommendations.",
        )

    created_items: list[ProjectRecommendation] = []
    for proj in raw_projects[:3]:
        gh = await verify_or_find_github_repo(
            proj.get("candidate_github_url"),
            str(proj.get("github_search_query") or proj.get("title") or ""),
        )
        rec = ProjectRecommendation(
            user_id=current_user.id,
            title=str(proj.get("title") or "Custom Project")[:180],
            problem_statement=str(proj.get("problem_statement") or ""),
            technologies=[str(t) for t in (proj.get("technologies") or [])],
            features=[str(f) for f in (proj.get("features") or [])],
            difficulty=str(proj.get("difficulty") or payload.experience_level),
            development_roadmap=[str(step) for step in (proj.get("development_roadmap") or [])],
            github_repo_name=gh["repo_name"],
            github_url=gh["url"],
            github_stars=gh["stars"],
            github_verified=gh["verified"],
            skills_input=payload.skills.strip(),
            interests_input=payload.interests.strip(),
            experience_level=payload.experience_level,
            career_goal=career_goal,
        )
        db.add(rec)
        created_items.append(rec)

    db.commit()
    for item in created_items:
        db.refresh(item)
    return [ProjectRecommendationOut.model_validate(item) for item in created_items]
