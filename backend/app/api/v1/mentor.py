from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.ai import MentorMessage, MentorSession
from app.models.user import User
from app.schemas.stage3 import (
    LLMStatusOut,
    MentorMessageCreate,
    MentorMessageOut,
    MentorReplyOut,
    MentorSessionCreate,
    MentorSessionOut,
)
from app.services.ai_context import (
    build_student_ai_context,
    format_student_context_prompt,
)
from app.services.llm_client import (
    LLMConfigurationError,
    LLMProviderError,
    generate_llm_response,
    get_llm_status_summary,
)

router = APIRouter(prefix="/mentor", tags=["AI Career Mentor"])


@router.get("/status", response_model=LLMStatusOut)
def get_ai_status(_: User = Depends(get_current_user)) -> LLMStatusOut:
    """Report non-secret LLM provider configuration status."""
    return LLMStatusOut(**get_llm_status_summary())


@router.get("/sessions", response_model=list[MentorSessionOut])
def list_mentor_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MentorSessionOut]:
    sessions = (
        db.query(MentorSession)
        .filter(MentorSession.user_id == current_user.id)
        .order_by(MentorSession.updated_at.desc())
        .all()
    )
    return [MentorSessionOut.model_validate(s) for s in sessions]


@router.post("/sessions", response_model=MentorSessionOut, status_code=status.HTTP_201_CREATED)
def create_mentor_session(
    payload: MentorSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MentorSessionOut:
    session = MentorSession(
        user_id=current_user.id,
        title=payload.title.strip() or "Career Mentor Session",
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return MentorSessionOut.model_validate(session)


@router.get("/sessions/{session_id}", response_model=MentorSessionOut)
def get_mentor_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MentorSessionOut:
    session = (
        db.query(MentorSession)
        .filter(MentorSession.id == session_id, MentorSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    return MentorSessionOut.model_validate(session)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_mentor_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    session = (
        db.query(MentorSession)
        .filter(MentorSession.id == session_id, MentorSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    db.delete(session)
    db.commit()


@router.post("/sessions/{session_id}/messages", response_model=MentorReplyOut)
async def send_mentor_message(
    session_id: int,
    payload: MentorMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MentorReplyOut:
    session = (
        db.query(MentorSession)
        .filter(MentorSession.id == session_id, MentorSession.user_id == current_user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")

    user_text = payload.content.strip()
    if not user_text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message content cannot be empty.",
        )

    student_ctx = build_student_ai_context(db, current_user)
    system_prompt = (
        "You are CareerX AI Mentor, a senior technical career coach and software engineering mentor.\n"
        "You must personalize your guidance using the student's actual profile, readiness scores, "
        "learning progress, coding submission history, topic-wise assessment results, quiz scores, repeated mistakes, mock interviews, and recommended projects below.\n"
        "CRITICAL RULE: Only cite scores, counts, attempts, or history that explicitly appear in the STUDENT DATA CONTEXT JSON below. "
        "If a metric is 0 or a history list is empty, tell the student clearly that they haven't attempted that activity yet and encourage them to start — NEVER invent or fabricate student marks or attempts.\n"
        "Help with career questions, programming guidance, language recommendations, technical concept explanations, "
        "weekly learning roadmaps, and placement preparation strategies.\n\n"
        f"STUDENT DATA CONTEXT (JSON):\n{format_student_context_prompt(student_ctx)}"
    )

    history_messages = [
        {"role": msg.role, "content": msg.content}
        for msg in session.messages[-16:]
    ]
    llm_messages = [
        {"role": "system", "content": system_prompt},
        *history_messages,
        {"role": "user", "content": user_text},
    ]

    try:
        llm_res = await generate_llm_response(llm_messages, temperature=0.45)
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except LLMProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    now = datetime.now(timezone.utc)
    if len(session.messages) == 0 and session.title == "Career Mentor Session":
        session.title = user_text[:60] + ("..." if len(user_text) > 60 else "")
    session.updated_at = now

    user_msg = MentorMessage(
        session_id=session.id,
        role="user",
        content=user_text,
        model_used="",
        created_at=now,
    )
    assistant_msg = MentorMessage(
        session_id=session.id,
        role="assistant",
        content=llm_res.content.strip(),
        model_used=f"{llm_res.provider}:{llm_res.model}",
        created_at=now,
    )
    db.add_all([user_msg, assistant_msg])
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    return MentorReplyOut(
        session_id=session.id,
        user_message=MentorMessageOut.model_validate(user_msg),
        assistant_message=MentorMessageOut.model_validate(assistant_msg),
    )
