from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.resume import ResumeDocument
from app.models.user import StudentProfile, User
from app.schemas.stage4 import (
    ResumeDocumentOut,
    ResumeDocumentPayload,
    ResumeSummaryGenOut,
    ResumeSummaryGenRequest,
)
from app.services.ai_context import (
    build_student_ai_context,
    format_student_context_prompt,
)
from app.services.llm_client import (
    LLMConfigurationError,
    LLMProviderError,
    generate_llm_response,
)
from app.services.resume_pdf import build_resume_pdf_bytes

router = APIRouter(prefix="/resume", tags=["AI Resume Builder"])


def _get_or_init_resume(db: Session, user: User) -> ResumeDocument:
    doc = db.query(ResumeDocument).filter(ResumeDocument.user_id == user.id).first()
    if doc:
        return doc

    profile = db.query(StudentProfile).filter(StudentProfile.user_id == user.id).first()
    doc = ResumeDocument(
        user_id=user.id,
        template_id="modern_clean",
        full_name=user.full_name,
        email=user.email,
        headline=profile.target_role if profile else "Software Development Engineer",
        summary="",
        education=[
            {
                "institution": profile.college if (profile and profile.college) else "University / Institute",
                "degree": f"{profile.degree} in {profile.branch}" if profile else "B.Tech Computer Science",
                "year": str(profile.graduation_year) if profile else "2027",
                "grade": "",
            }
        ],
        skills=[profile.preferred_language if profile else "Python", "Data Structures", "SQL", "Git"],
        projects=[],
        internships=[],
        certifications=[],
        achievements=[],
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.get("", response_model=ResumeDocumentOut)
def get_resume(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeDocumentOut:
    doc = _get_or_init_resume(db, current_user)
    return ResumeDocumentOut.model_validate(doc)


@router.put("", response_model=ResumeDocumentOut)
def save_resume(
    payload: ResumeDocumentPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeDocumentOut:
    doc = _get_or_init_resume(db, current_user)

    doc.template_id = payload.template_id
    doc.full_name = payload.full_name.strip()
    doc.email = payload.email.strip()
    doc.phone = payload.phone.strip()
    doc.location = payload.location.strip()
    doc.linkedin_url = payload.linkedin_url.strip()
    doc.github_url = payload.github_url.strip()
    doc.portfolio_url = payload.portfolio_url.strip()
    doc.headline = payload.headline.strip()
    doc.summary = payload.summary.strip()
    doc.education = [e.model_dump() for e in payload.education]
    doc.skills = [s.strip() for s in payload.skills if s.strip()]
    doc.projects = [p.model_dump() for p in payload.projects]
    doc.internships = [i.model_dump() for i in payload.internships]
    doc.certifications = [c.strip() for c in payload.certifications if c.strip()]
    doc.achievements = [a.strip() for a in payload.achievements if a.strip()]
    doc.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(doc)
    return ResumeDocumentOut.model_validate(doc)


@router.post("/generate-summary", response_model=ResumeSummaryGenOut)
async def generate_professional_summary(
    payload: ResumeSummaryGenRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeSummaryGenOut:
    """Generate a tailored, concise professional resume summary using the configured LLM API."""
    ctx = build_student_ai_context(db, current_user)
    target = payload.target_role.strip() or ctx["student"]["target_role"]

    prompt = (
        f"Write a crisp, ATS-friendly 3-sentence Professional Summary for a resume targeting '{target}'.\n"
        f"Skills: {', '.join(payload.skills) if payload.skills else ctx['student']['preferred_language']}\n"
        f"Key Highlights/Projects: {payload.highlights or 'See student coding and academic background below.'}\n"
        "Avoid buzzwords, keep it concrete, metric-oriented, and third-person implied (no 'I' or 'my').\n\n"
        f"STUDENT CONTEXT:\n{format_student_context_prompt(ctx)}"
    )

    try:
        llm_res = await generate_llm_response(
            [
                {"role": "system", "content": "You are an expert technical resume writer. Return only the 3-sentence summary paragraph."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.4,
        )
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except LLMProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return ResumeSummaryGenOut(
        summary=llm_res.content.strip(),
        model_used=f"{llm_res.provider}:{llm_res.model}",
    )


@router.get("/export-pdf")
def export_resume_pdf(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Generate and stream the student's current resume as a downloadable PDF."""
    doc = _get_or_init_resume(db, current_user)
    pdf_bytes = build_resume_pdf_bytes(
        {
            "template_id": doc.template_id,
            "full_name": doc.full_name,
            "email": doc.email,
            "phone": doc.phone,
            "location": doc.location,
            "linkedin_url": doc.linkedin_url,
            "github_url": doc.github_url,
            "portfolio_url": doc.portfolio_url,
            "headline": doc.headline,
            "summary": doc.summary,
            "education": doc.education,
            "skills": doc.skills,
            "projects": doc.projects,
            "internships": doc.internships,
            "certifications": doc.certifications,
            "achievements": doc.achievements,
        }
    )
    safe_name = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in (doc.full_name or "CareerX_Resume"))
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_Resume.pdf"'},
    )
