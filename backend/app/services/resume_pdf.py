from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer


TEMPLATE_ACCENTS = {
    "modern_clean": colors.HexColor("#4F46E5"),
    "classic_ats": colors.HexColor("#0F172A"),
    "executive_minimal": colors.HexColor("#0369A1"),
}


def _esc(val: str) -> str:
    return escape(val or "").replace("\n", "<br/>")


def build_resume_pdf_bytes(resume_data: dict) -> bytes:
    """Render structured student resume into a clean ATS-friendly PDF binary."""
    buf = BytesIO()
    template_id = resume_data.get("template_id", "modern_clean")
    accent = TEMPLATE_ACCENTS.get(template_id, TEMPLATE_ACCENTS["modern_clean"])

    doc = SimpleDocTemplate(
        buf,
        pagesize=LETTER,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
        title=f"{resume_data.get('full_name', 'Resume')} - CareerX AI",
    )

    styles = getSampleStyleSheet()
    name_style = ParagraphStyle(
        "CXName",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18 if template_id != "classic_ats" else 17,
        leading=22,
        textColor=accent if template_id == "modern_clean" else colors.HexColor("#0F172A"),
        alignment=1 if template_id == "classic_ats" else 0,
        spaceAfter=2,
    )
    headline_style = ParagraphStyle(
        "CXHeadline",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        textColor=colors.HexColor("#334155"),
        alignment=1 if template_id == "classic_ats" else 0,
        spaceAfter=3,
    )
    contact_style = ParagraphStyle(
        "CXContact",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#475569"),
        alignment=1 if template_id == "classic_ats" else 0,
        spaceAfter=8,
    )
    section_style = ParagraphStyle(
        "CXSection",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=13,
        textColor=accent,
        spaceBefore=8,
        spaceAfter=3,
    )
    body_style = ParagraphStyle(
        "CXBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=3,
    )
    bullet_style = ParagraphStyle(
        "CXBullet",
        parent=body_style,
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=2,
    )

    story = []
    story.append(Paragraph(_esc(resume_data.get("full_name") or "Student Name"), name_style))
    if resume_data.get("headline"):
        story.append(Paragraph(_esc(resume_data["headline"]), headline_style))

    contact_parts = [
        p
        for p in [
            resume_data.get("email"),
            resume_data.get("phone"),
            resume_data.get("location"),
            resume_data.get("linkedin_url"),
            resume_data.get("github_url"),
            resume_data.get("portfolio_url"),
        ]
        if p and str(p).strip()
    ]
    if contact_parts:
        story.append(Paragraph(_esc(" | ".join(contact_parts)), contact_style))

    story.append(HRFlowable(width="100%", thickness=1, color=accent, spaceAfter=6))

    def add_section_header(title: str) -> None:
        story.append(Paragraph(_esc(title.upper()), section_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#CBD5E1"), spaceAfter=4))

    if resume_data.get("summary"):
        add_section_header("Professional Summary")
        story.append(Paragraph(_esc(resume_data["summary"]), body_style))

    skills = [s for s in (resume_data.get("skills") or []) if str(s).strip()]
    if skills:
        add_section_header("Technical Skills")
        story.append(Paragraph(_esc(", ".join(skills)), body_style))

    education = resume_data.get("education") or []
    if education:
        add_section_header("Education")
        for edu in education:
            line = f"<b>{_esc(edu.get('institution', ''))}</b>"
            if edu.get("degree"):
                line += f" — {_esc(edu['degree'])}"
            if edu.get("year"):
                line += f" ({_esc(str(edu['year']))})"
            if edu.get("grade"):
                line += f" · {_esc(str(edu['grade']))}"
            story.append(Paragraph(line, body_style))

    internships = resume_data.get("internships") or []
    if internships:
        add_section_header("Internships & Experience")
        for exp in internships:
            header = f"<b>{_esc(exp.get('role', ''))}</b> — {_esc(exp.get('company', ''))}"
            if exp.get("duration"):
                header += f" ({_esc(exp['duration'])})"
            story.append(Paragraph(header, body_style))
            for b in exp.get("highlights") or []:
                if str(b).strip():
                    story.append(Paragraph(f"• {_esc(b)}", bullet_style))

    projects = resume_data.get("projects") or []
    if projects:
        add_section_header("Projects")
        for proj in projects:
            header = f"<b>{_esc(proj.get('title', ''))}</b>"
            if proj.get("tech_stack"):
                header += f" | <i>{_esc(proj['tech_stack'])}</i>"
            story.append(Paragraph(header, body_style))
            if proj.get("description"):
                story.append(Paragraph(_esc(proj["description"]), body_style))
            for b in proj.get("highlights") or []:
                if str(b).strip():
                    story.append(Paragraph(f"• {_esc(b)}", bullet_style))

    certs = [c for c in (resume_data.get("certifications") or []) if str(c).strip()]
    if certs:
        add_section_header("Certifications")
        for cert in certs:
            story.append(Paragraph(f"• {_esc(cert)}", bullet_style))

    achievements = [a for a in (resume_data.get("achievements") or []) if str(a).strip()]
    if achievements:
        add_section_header("Achievements")
        for ach in achievements:
            story.append(Paragraph(f"• {_esc(ach)}", bullet_style))

    story.append(Spacer(1, 4))
    doc.build(story)
    return buf.getvalue()
