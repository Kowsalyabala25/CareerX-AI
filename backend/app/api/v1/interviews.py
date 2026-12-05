from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.ai import InterviewSession, InterviewTurn
from app.models.user import StudentProfile, User
from app.schemas.stage3 import (
    InterviewAnswerRequest,
    InterviewSessionOut,
    InterviewStartRequest,
)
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
from app.services.personalization import recompute_student_analytics

router = APIRouter(prefix="/interviews", tags=["AI Mock Interviews"])

TRACK_DESCRIPTIONS = {
    "technical": "Core Data Structures, Algorithms, System Design, and CS Fundamentals",
    "hr": "Behavioral STAR responses, ownership, conflict resolution, and career motivation",
    "java": "Java internals, JVM memory model, Collections, Concurrency, and Spring/OOP",
    "python": "Python internals, memory/GIL, async, data structures, and clean design",
    "aptitude": "Structured analytical reasoning, quantitative estimation, and logical puzzles",
}


@router.get("", response_model=list[InterviewSessionOut])
def list_interviews(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[InterviewSessionOut]:
    sessions = (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == current_user.id)
        .order_by(InterviewSession.created_at.desc())
        .limit(20)
        .all()
    )
    return [InterviewSessionOut.model_validate(s) for s in sessions]


@router.get("/{session_id}", response_model=InterviewSessionOut)
def get_interview_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewSessionOut:
    session = (
        db.query(InterviewSession)
        .filter(
            InterviewSession.id == session_id,
            InterviewSession.user_id == current_user.id,
        )
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview session not found.")
    return InterviewSessionOut.model_validate(session)


@router.post("", response_model=InterviewSessionOut, status_code=status.HTTP_201_CREATED)
async def start_mock_interview(
    payload: InterviewStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewSessionOut:
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )
    target_role = (
        payload.target_role.strip()
        or (profile.target_role if profile else "Software Development Engineer")
    )
    student_ctx = build_student_ai_context(db, current_user)
    track_desc = TRACK_DESCRIPTIONS.get(payload.interview_type, payload.interview_type)

    prompt = (
        f"You are conducting a {payload.difficulty} {payload.interview_type.upper()} interview "
        f"({track_desc}) for a candidate targeting '{target_role}'.\n"
        "Generate Question #1 tailored to the student's background and weak topics.\n"
        "Respond strictly as JSON:\n"
        '{"question": "clear, realistic interview question", "focus_topic": "short topic label"}\n\n'
        f"STUDENT CONTEXT:\n{format_student_context_prompt(student_ctx)}"
    )

    try:
        llm_res = await generate_llm_response(
            [
                {
                    "role": "system",
                    "content": "You are an expert technical and HR interviewer. Return valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.5,
            json_mode=True,
        )
        parsed = parse_llm_json(llm_res.content)
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except LLMProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    question_text = str(parsed.get("question") or "").strip()
    if not question_text:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="LLM returned an empty interview question.",
        )

    session = InterviewSession(
        user_id=current_user.id,
        interview_type=payload.interview_type,
        difficulty=payload.difficulty,
        target_role=target_role,
        total_questions=payload.total_questions,
        status="in_progress",
        model_used=f"{llm_res.provider}:{llm_res.model}",
    )
    db.add(session)
    db.flush()

    db.add(
        InterviewTurn(
            session_id=session.id,
            turn_number=1,
            question=question_text,
            focus_topic=str(parsed.get("focus_topic") or "Core Concepts")[:100],
            is_answered=False,
        )
    )
    db.commit()
    db.refresh(session)
    return InterviewSessionOut.model_validate(session)


@router.post("/{session_id}/answer", response_model=InterviewSessionOut)
async def submit_interview_answer(
    session_id: int,
    payload: InterviewAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewSessionOut:
    session = (
        db.query(InterviewSession)
        .filter(
            InterviewSession.id == session_id,
            InterviewSession.user_id == current_user.id,
        )
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview session not found.")
    if session.status == "completed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Interview already completed.")

    current_turn = next((t for t in session.turns if not t.is_answered), None)
    if not current_turn:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No pending question found.")

    is_final_turn = current_turn.turn_number >= session.total_questions
    prior_turns_summary = [
        {
            "turn": t.turn_number,
            "question": t.question,
            "answer": t.student_answer,
            "technical_score": t.technical_score,
            "communication_score": t.communication_score,
        }
        for t in session.turns
        if t.is_answered
    ]

    eval_instruction = (
        f"Evaluate the candidate's answer to Question #{current_turn.turn_number} "
        f"in a {session.difficulty} {session.interview_type.upper()} interview for '{session.target_role}'.\n"
        f"Question: {current_turn.question}\n"
        f"Candidate Answer: {payload.answer.strip()}\n"
        f"Previous Turns: {prior_turns_summary}\n\n"
        "Respond strictly as JSON with:\n"
        "{\n"
        '  "technical_score": 0-100 number,\n'
        '  "communication_score": 0-100 number,\n'
        '  "technical_feedback": "specific feedback on technical accuracy/depth",\n'
        '  "communication_feedback": "feedback on clarity, structure, conciseness",\n'
        '  "ideal_answer_points": ["key point 1", "key point 2"],\n'
    )
    if is_final_turn:
        eval_instruction += (
            '  "final_report": {\n'
            '    "summary": "overall performance synthesis",\n'
            '    "strengths": ["strength 1", "strength 2"],\n'
            '    "improvements": ["area 1", "area 2"],\n'
            '    "next_steps": ["actionable next step 1", "actionable next step 2"]\n'
            "  }\n"
            "}"
        )
    else:
        eval_instruction += (
            '  "next_question": "next dynamic follow-up or new question",\n'
            '  "next_focus_topic": "short topic label"\n'
            "}"
        )

    try:
        llm_res = await generate_llm_response(
            [
                {
                    "role": "system",
                    "content": "You are a rigorous AI interviewer evaluating candidate responses objectively. Return valid JSON only.",
                },
                {"role": "user", "content": eval_instruction},
            ],
            temperature=0.35,
            json_mode=True,
        )
        parsed = parse_llm_json(llm_res.content)
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except LLMProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    tech_score = max(0.0, min(100.0, float(parsed.get("technical_score", 0))))
    comm_score = max(0.0, min(100.0, float(parsed.get("communication_score", 0))))

    current_turn.student_answer = payload.answer.strip()
    current_turn.technical_score = round(tech_score, 1)
    current_turn.communication_score = round(comm_score, 1)
    current_turn.technical_feedback = str(parsed.get("technical_feedback") or "")
    current_turn.communication_feedback = str(parsed.get("communication_feedback") or "")
    current_turn.ideal_answer_points = [
        str(p) for p in (parsed.get("ideal_answer_points") or [])
    ]
    current_turn.is_answered = True
    session.model_used = f"{llm_res.provider}:{llm_res.model}"

    if is_final_turn:
        db.flush()
        answered_turns = [t for t in session.turns if t.is_answered]
        avg_tech = round(
            sum(t.technical_score or 0 for t in answered_turns) / len(answered_turns), 1
        )
        avg_comm = round(
            sum(t.communication_score or 0 for t in answered_turns) / len(answered_turns), 1
        )
        overall = round(avg_tech * 0.65 + avg_comm * 0.35, 1)

        session.technical_score = avg_tech
        session.communication_score = avg_comm
        session.overall_score = overall
        session.status = "completed"
        session.final_report = parsed.get("final_report") or {
            "summary": "Interview completed.",
            "strengths": [],
            "improvements": [],
            "next_steps": [],
        }

        profile = (
            db.query(StudentProfile)
            .filter(StudentProfile.user_id == current_user.id)
            .first()
        )
        if profile:
            profile.interview_score = overall
            recompute_student_analytics(
                db,
                current_user.id,
                xp_earned=90,
                xp_source_type="interview",
                xp_ref_key=f"interview:{session.id}",
                xp_description=f"Completed {session.interview_type} Mock Interview",
                record_activity=True,
            )
    else:
        next_q = str(parsed.get("next_question") or "").strip()
        if not next_q:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="LLM did not generate the next interview question.",
            )
        db.add(
            InterviewTurn(
                session_id=session.id,
                turn_number=current_turn.turn_number + 1,
                question=next_q,
                focus_topic=str(parsed.get("next_focus_topic") or "Follow-up")[:100],
                is_answered=False,
            )
        )
        db.commit()

    db.refresh(session)
    return InterviewSessionOut.model_validate(session)
