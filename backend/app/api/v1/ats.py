from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.resume import ATSAnalysisReport
from app.models.user import StudentProfile, User
from app.schemas.stage4 import ATSAnalysisReportOut
from app.services.ats_analyzer import (
    analyze_resume_against_jd,
    extract_resume_text,
)
from app.services.personalization import recompute_student_analytics

router = APIRouter(prefix="/ats", tags=["ATS Resume Analyzer"])


@router.get("/history", response_model=list[ATSAnalysisReportOut])
def list_ats_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ATSAnalysisReportOut]:
    reports = (
        db.query(ATSAnalysisReport)
        .filter(ATSAnalysisReport.user_id == current_user.id)
        .order_by(ATSAnalysisReport.created_at.desc())
        .limit(15)
        .all()
    )
    return [ATSAnalysisReportOut.model_validate(r) for r in reports]


@router.post("/analyze", response_model=ATSAnalysisReportOut)
async def analyze_uploaded_resume(
    file: UploadFile = File(...),
    job_description: str = Form(..., min_length=20, max_length=15000),
    target_role: str = Form(default="", max_length=140),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ATSAnalysisReportOut:
    """Extract text from uploaded PDF/DOCX and compute an estimated ATS compatibility report."""
    content = await file.read()
    filename = file.filename or "resume"

    try:
        resume_text, file_type = extract_resume_text(filename, content)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    analysis = await analyze_resume_against_jd(
        resume_text=resume_text,
        job_description=job_description.strip(),
        target_role=target_role.strip(),
    )

    report = ATSAnalysisReport(
        user_id=current_user.id,
        filename=filename[:255],
        file_type=file_type,
        target_role=target_role.strip() or "Target Role",
        estimated_score=analysis["estimated_score"],
        keyword_match_score=analysis["keyword_match_score"],
        section_completeness_score=analysis["section_completeness_score"],
        impact_metrics_score=analysis["impact_metrics_score"],
        matched_keywords=analysis["matched_keywords"],
        missing_keywords=analysis["missing_keywords"],
        skill_gaps=analysis["skill_gaps"],
        section_feedback=analysis["section_feedback"],
        extracted_char_count=analysis["extracted_char_count"],
        ai_feedback_used=analysis["ai_feedback_used"],
    )
    db.add(report)
    db.flush()

    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )
    if profile:
        profile.resume_score = analysis["estimated_score"]
        recompute_student_analytics(
            db,
            current_user.id,
            xp_earned=25,
            xp_source_type="ats",
            xp_ref_key=f"ats:{report.id}",
            xp_description=f"ATS Resume Scan: {report.filename}",
            record_activity=True,
        )
    else:
        db.commit()

    db.refresh(report)
    return ATSAnalysisReportOut.model_validate(report)
