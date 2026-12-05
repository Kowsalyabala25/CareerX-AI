from io import BytesIO
import re
from docx import Document
from pypdf import PdfReader

from app.services.llm_client import (
    LLMConfigurationError,
    LLMProviderError,
    generate_llm_response,
    parse_llm_json,
)

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB

STOPWORDS = {
    "and", "the", "for", "with", "that", "this", "from", "are", "was", "will",
    "have", "has", "had", "into", "your", "our", "you", "able", "work", "team",
    "role", "years", "year", "experience", "using", "such", "about", "strong",
    "good", "skills", "knowledge", "understanding", "development", "software",
    "engineering", "engineer", "developer", "application", "applications",
    "building", "build", "design", "must", "should", "preferred", "required",
    "plus", "etc", "including", "both", "well", "within", "across", "looking",
}

MULTI_WORD_SKILLS = [
    "system design", "data structures", "machine learning", "deep learning",
    "rest api", "restful apis", "spring boot", "node.js", "react.js",
    "next.js", "tailwind css", "unit testing", "ci/cd", "problem solving",
    "object oriented", "computer networks", "operating systems", "cloud computing",
    "version control", "agile", "sql", "nosql",
]

ACTION_VERBS = {
    "built", "designed", "implemented", "optimized", "reduced", "improved",
    "scaled", "developed", "engineered", "automated", "architected", "deployed",
    "integrated", "created", "launched", "accelerated", "refactored", "tested",
}


def extract_resume_text(filename: str, content_bytes: bytes) -> tuple[str, str]:
    """Extract plain text from uploaded PDF or DOCX bytes."""
    lower = (filename or "").lower()
    if len(content_bytes) == 0:
        raise ValueError("Uploaded file is empty.")
    if len(content_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("Uploaded file exceeds the 5 MB size limit.")

    if lower.endswith(".pdf"):
        try:
            reader = PdfReader(BytesIO(content_bytes))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n".join(pages).strip()
        except Exception as exc:
            raise ValueError(f"Could not parse PDF file: {exc}") from exc
        if len(text) < 25:
            raise ValueError("PDF contains insufficient readable text (scanned image PDFs without text layer cannot be parsed).")
        return text, "pdf"

    if lower.endswith(".docx"):
        try:
            doc = Document(BytesIO(content_bytes))
            parts = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    row_vals = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_vals:
                        parts.append(" | ".join(row_vals))
            text = "\n".join(parts).strip()
        except Exception as exc:
            raise ValueError(f"Could not parse DOCX file: {exc}") from exc
        if len(text) < 25:
            raise ValueError("DOCX document contains insufficient readable text.")
        return text, "docx"

    raise ValueError("Unsupported file format. Upload a .pdf or .docx resume.")


def _extract_jd_keywords(job_description: str) -> list[str]:
    jd_lower = job_description.lower()
    found: list[str] = []

    for phrase in MULTI_WORD_SKILLS:
        if phrase in jd_lower:
            found.append(phrase)

    tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9+#./-]{1,30}", jd_lower)
    freq: dict[str, int] = {}
    for tok in tokens:
        clean = tok.strip(".,;:/-")
        if len(clean) < 2 or clean in STOPWORDS:
            continue
        freq[clean] = freq.get(clean, 0) + 1

    sorted_tokens = sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))
    for tok, _ in sorted_tokens:
        if tok not in found and not any(tok in phrase.split() for phrase in found):
            found.append(tok)
        if len(found) >= 24:
            break

    return found


async def analyze_resume_against_jd(
    resume_text: str,
    job_description: str,
    target_role: str = "",
) -> dict:
    """Compute a transparent estimated ATS compatibility score and section-wise feedback."""
    resume_lower = resume_text.lower()
    jd_keywords = _extract_jd_keywords(job_description)

    matched = [kw for kw in jd_keywords if kw in resume_lower]
    missing = [kw for kw in jd_keywords if kw not in resume_lower]

    keyword_score = (
        round((len(matched) / len(jd_keywords)) * 100.0, 1) if jd_keywords else 70.0
    )

    # Section completeness check
    has_email = bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", resume_text))
    has_phone = bool(re.search(r"\+?\d[\d\s\-()]{7,}", resume_text))
    has_summary = any(w in resume_lower for w in ("summary", "objective", "profile"))
    has_skills = "skill" in resume_lower or "technologies" in resume_lower
    has_exp_or_proj = any(
        w in resume_lower for w in ("project", "experience", "internship", "employment")
    )
    has_education = any(
        w in resume_lower for w in ("education", "b.tech", "b.e", "bachelor", "university", "college")
    )

    section_checks = [
        ("Contact Information", has_email and has_phone),
        ("Professional Summary", has_summary),
        ("Technical Skills", has_skills),
        ("Projects / Experience", has_exp_or_proj),
        ("Education", has_education),
    ]
    passed_sections = sum(1 for _, ok in section_checks if ok)
    section_score = round((passed_sections / len(section_checks)) * 100.0, 1)

    # Impact & quantification metrics check
    numbers_count = len(re.findall(r"\b\d+(?:\.\d+)?%|\b\d+\+?\s*(?:ms|s|users|requests|x|projects|students)", resume_lower))
    verb_hits = sum(1 for v in ACTION_VERBS if re.search(rf"\b{v}\b", resume_lower))
    impact_score = round(min(100.0, numbers_count * 16.0 + verb_hits * 9.0), 1)

    estimated_score = round(
        keyword_score * 0.50 + section_score * 0.25 + impact_score * 0.25, 1
    )

    section_feedback = [
        {
            "section": "Contact & Header",
            "status": "strong" if (has_email and has_phone) else "needs_work",
            "feedback": (
                "Email and phone detected cleanly."
                if (has_email and has_phone)
                else "Ensure a plain-text email address and phone number appear at the top."
            ),
        },
        {
            "section": "Summary & Role Alignment",
            "status": "strong" if has_summary else "needs_work",
            "feedback": (
                "Summary section detected."
                if has_summary
                else "Add a concise 2-3 sentence Professional Summary tailored to the target role."
            ),
        },
        {
            "section": "Technical Skills & Keywords",
            "status": "strong" if keyword_score >= 65 else "needs_work",
            "feedback": (
                f"Matched {len(matched)} of {len(jd_keywords)} extracted job-description keywords."
                + (f" Consider incorporating: {', '.join(missing[:6])}." if missing else "")
            ),
        },
        {
            "section": "Projects, Experience & Impact",
            "status": "strong" if (has_exp_or_proj and impact_score >= 60) else "needs_work",
            "feedback": (
                "Strong action verbs and quantified outcomes detected."
                if impact_score >= 60
                else "Add measurable metrics (e.g., latency %, test coverage %, users served) and strong action verbs."
            ),
        },
        {
            "section": "Education",
            "status": "strong" if has_education else "needs_work",
            "feedback": (
                "Education details detected."
                if has_education
                else "Include degree, institution, and graduation year clearly."
            ),
        },
    ]

    skill_gaps = [kw for kw in missing[:8]]
    ai_feedback_used = "deterministic"

    # Optional LLM enrichment when configured (never blocks transparent deterministic score)
    try:
        llm_prompt = (
            "Review this resume excerpt against the target job description and missing keywords.\n"
            f"Target Role: {target_role or 'Software Engineer'}\n"
            f"Missing Keywords: {missing[:10]}\n"
            f"Resume Text (truncated):\n{resume_text[:3000]}\n\n"
            f"Job Description (truncated):\n{job_description[:1800]}\n\n"
            "Return JSON with:\n"
            '{"skill_gaps": ["concise gap 1", "concise gap 2"], '
            '"section_tips": {"Summary & Role Alignment": "tip", "Projects, Experience & Impact": "tip"}}'
        )
        llm_res = await generate_llm_response(
            [
                {"role": "system", "content": "You are a technical resume reviewer. Return valid JSON only."},
                {"role": "user", "content": llm_prompt},
            ],
            temperature=0.3,
            json_mode=True,
        )
        parsed = parse_llm_json(llm_res.content)
        if isinstance(parsed.get("skill_gaps"), list) and parsed["skill_gaps"]:
            skill_gaps = [str(g) for g in parsed["skill_gaps"][:8]]
        tips = parsed.get("section_tips") or {}
        for item in section_feedback:
            if item["section"] in tips and str(tips[item["section"]]).strip():
                item["feedback"] = str(tips[item["section"]]).strip()
        ai_feedback_used = f"{llm_res.provider}:{llm_res.model}"
    except (LLMConfigurationError, LLMProviderError):
        pass

    return {
        "estimated_score": estimated_score,
        "keyword_match_score": keyword_score,
        "section_completeness_score": section_score,
        "impact_metrics_score": impact_score,
        "matched_keywords": matched,
        "missing_keywords": missing[:15],
        "skill_gaps": skill_gaps,
        "section_feedback": section_feedback,
        "extracted_char_count": len(resume_text),
        "ai_feedback_used": ai_feedback_used,
    }
