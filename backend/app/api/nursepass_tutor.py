from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import uuid

from ..database import get_db
from .nursepass_auth import get_current_user
from ..models_nursepass import (
    NursePassUserProfile,
    NursePassChatSession,
    NursePassChatMessage,
)
from ..ai.llm_service import shared_ai_service
from ..services.openai_service import parse_ai_json

router = APIRouter(prefix="/api/v1/nursepass/tutor", tags=["NursePass AI Nurse Tutor"])


class CreateSessionRequest(BaseModel):
    title: Optional[str] = "Clinical Nursing Consultation"
    exam_slug: str = "nclex-rn"
    learning_mode: str = "study"


class SendMessageRequest(BaseModel):
    text_content: Optional[str] = None
    message: Optional[str] = None


class GeneratePracticeRequest(BaseModel):
    topic: str
    exam_slug: Optional[str] = "nclex-rn"
    difficulty: Optional[str] = "medium"


@router.post("/sessions")
def create_tutor_session(
    req: CreateSessionRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Creates a new AI Tutor chat session."""
    session_id = f"session_{uuid.uuid4().hex[:12]}"
    session = NursePassChatSession(
        id=session_id,
        user_id=current_user.id,
        title=req.title or f"{req.learning_mode.replace('_', ' ').title()} Chat",
        exam_slug=req.exam_slug,
        learning_mode=req.learning_mode,
    )
    db.add(session)

    mode_titles = {
        "study": "Study Mode: Ask any nursing concept or pharmacology question for a structured clinical breakdown.",
        "clinical_reasoning": "Clinical Reasoning Mode: Analyze patient assessment cues, nursing diagnoses, and priority interventions step by step.",
        "exam_prep": f"Exam Prep Mode ({req.exam_slug.upper()}): Practice exam-aligned decision-making and clinical judgment strategies.",
        "case_discussion": "Case Discussion Mode: Share any clinical scenario to evaluate safety priorities and differential interventions.",
    }
    welcome_text = (
        f"Hello {current_user.full_name or 'Nurse'}. I am your NursePass AI Clinical Tutor. "
        f"{mode_titles.get(req.learning_mode, 'Ask any nursing licensure or clinical question.')}"
    )

    welcome_msg = NursePassChatMessage(
        session_id=session_id,
        sender="ai",
        text_content=welcome_text,
        suggested_questions_json=[
            "Explain Digoxin toxicity manifestations and hold parameters.",
            "Compare priority resuscitation in DKA vs HHS.",
            "Review IV Heparin monitoring and antidote protocols.",
        ],
    )
    db.add(welcome_msg)
    db.commit()
    db.refresh(session)

    return {"status": "success", "session": session}


@router.get("/sessions")
def get_tutor_sessions(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches user's chat session history."""
    sessions = (
        db.query(NursePassChatSession)
        .filter(NursePassChatSession.user_id == current_user.id)
        .order_by(NursePassChatSession.updated_at.desc())
        .all()
    )
    return {"status": "success", "sessions": sessions}


@router.get("/sessions/{session_id}")
def get_tutor_session_detail(
    session_id: str,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches session info and complete message thread."""
    session = (
        db.query(NursePassChatSession)
        .filter(
            NursePassChatSession.id == session_id,
            NursePassChatSession.user_id == current_user.id,
        )
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = (
        db.query(NursePassChatMessage)
        .filter(NursePassChatMessage.session_id == session_id)
        .order_by(NursePassChatMessage.created_at.asc())
        .all()
    )
    return {"status": "success", "session": session, "messages": messages}


@router.post("/sessions/{session_id}/message")
async def send_tutor_message(
    session_id: str,
    req: SendMessageRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Sends user message and generates clinical AI tutor response via configured LLM."""
    content = (req.text_content or req.message or "").strip()
    if not content:
        raise HTTPException(status_code=400, detail="Message text cannot be empty")

    session = (
        db.query(NursePassChatSession)
        .filter(
            NursePassChatSession.id == session_id,
            NursePassChatSession.user_id == current_user.id,
        )
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    recent_history = (
        db.query(NursePassChatMessage)
        .filter(NursePassChatMessage.session_id == session_id)
        .order_by(NursePassChatMessage.created_at.desc())
        .limit(8)
        .all()
    )
    history_text = "\n".join(
        f"{m.sender.upper()}: {m.text_content}" for m in reversed(recent_history)
    )

    system_prompt = (
        f"You are NursePass AI Clinical Nurse Educator preparing a nurse for {session.exam_slug.upper()} "
        f"in '{session.learning_mode}' mode. Provide accurate, evidence-based clinical reasoning, "
        "priority nursing actions, normal lab ranges when relevant, and safety precautions.\n"
        'Return strict JSON with keys: "reply" (markdown string) and "suggested_questions" (list of 3 follow-up question strings).'
    )
    user_prompt = f"Conversation history:\n{history_text}\n\nLatest question:\n{content}"

    ai_res = await shared_ai_service.generate_completion(
        prompt=user_prompt,
        system_prompt=system_prompt,
        application_type="NURSEPASS",
        temperature=0.3,
        max_tokens=1200,
        response_json=True,
    )
    raw = str(ai_res.get("completion", ""))
    try:
        parsed = parse_ai_json(raw)
        ai_reply = str(parsed.get("reply") or "").strip()
        suggested = parsed.get("suggested_questions") or []
    except Exception:
        ai_reply = raw.strip()
        suggested = []

    if not ai_reply:
        raise HTTPException(status_code=502, detail="AI Tutor returned an empty response")

    user_msg = NursePassChatMessage(
        session_id=session_id,
        sender="user",
        text_content=content,
    )
    db.add(user_msg)

    ai_msg = NursePassChatMessage(
        session_id=session_id,
        sender="ai",
        text_content=ai_reply,
        suggested_questions_json=suggested[:3] if isinstance(suggested, list) else [],
    )
    db.add(ai_msg)

    session.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(user_msg)
    db.refresh(ai_msg)

    return {"status": "success", "user_message": user_msg, "ai_message": ai_msg}


@router.post("/generate-practice")
async def generate_practice_questions(
    req: GeneratePracticeRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
):
    """Generates 5 evidence-based practice MCQs via configured AI model."""
    system_prompt = (
        f"You are an expert {(req.exam_slug or 'NCLEX-RN').upper()} item writer. "
        "Generate exactly 5 high-yield multiple-choice nursing questions on the requested topic and difficulty.\n"
        "Return STRICT JSON: {\"questions\": [{\"id\": 1, \"stem\": \"...\", "
        "\"options\": [{\"id\": \"A\", \"text\": \"...\"}, ... 4 options A-D], "
        "\"correct\": \"A\", \"rationale\": \"...\"}]}"
    )
    ai_res = await shared_ai_service.generate_completion(
        prompt=f"Topic: {req.topic}\nDifficulty: {req.difficulty or 'medium'}",
        system_prompt=system_prompt,
        application_type="NURSEPASS",
        temperature=0.4,
        max_tokens=1800,
        response_json=True,
    )
    raw = str(ai_res.get("completion", ""))
    try:
        parsed = parse_ai_json(raw)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI returned invalid practice question payload") from exc
    questions = parsed.get("questions") if isinstance(parsed, dict) else parsed
    if not isinstance(questions, list) or not questions:
        raise HTTPException(status_code=502, detail="AI returned invalid practice question payload")

    return {"status": "success", "topic": req.topic, "questions": questions}


@router.delete("/sessions/{session_id}")
def delete_tutor_session(
    session_id: str,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Deletes a chat session owned by the user."""
    session = (
        db.query(NursePassChatSession)
        .filter(
            NursePassChatSession.id == session_id,
            NursePassChatSession.user_id == current_user.id,
        )
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    db.query(NursePassChatMessage).filter(NursePassChatMessage.session_id == session_id).delete()
    db.delete(session)
    db.commit()
    return {"status": "success", "message": "Session deleted"}
