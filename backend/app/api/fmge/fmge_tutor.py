from datetime import datetime
import json
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...ai.llm_service import shared_ai_service
from ...database import get_db
from ...models_fmge import FMGETutorConversation, FMGEUserProfile
from ...services.openai_service import parse_ai_json
from .fmge_auth import get_fmge_current_user

fmge_tutor_router = APIRouter(prefix="/ai-tutor", tags=["FMGE AI Medical Tutor"])


class TutorChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    mode: str = "Professor Mode"
    subject: str = "General Medicine"


class VoiceTutorRequest(BaseModel):
    transcript: Optional[str] = None
    audio_text: Optional[str] = None
    conversation_id: Optional[str] = None
    mode: str = "Professor Mode"


class ImageAnalysisRequest(BaseModel):
    findings_description: Optional[str] = None
    clinical_context: Optional[str] = None
    modality: str = "Clinical Image / ECG / X-Ray"
    image_id: Optional[str] = None


class GenerateFlashcardsRequest(BaseModel):
    topic: str
    subject: str = "General Medicine"
    count: int = 5


class GenerateQuizRequest(BaseModel):
    topic: str
    subject: str = "General Medicine"
    count: int = 5


async def _run_tutor_completion(
    db: Session,
    current_user: FMGEUserProfile,
    user_text: str,
    mode: str,
    subject: str,
    conversation_id: Optional[str] = None,
):
    conv = None
    if conversation_id:
        conv = (
            db.query(FMGETutorConversation)
            .filter(FMGETutorConversation.id == conversation_id)
            .first()
        )
        if conv and conv.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Access denied to conversation.")

    if not conv:
        conv = FMGETutorConversation(
            id=f"tutor-{uuid.uuid4().hex[:10]}",
            user_id=current_user.id,
            title=user_text[:72],
            mode=mode,
            subject=subject,
            messages=[],
        )
        db.add(conv)

    weak_list = ", ".join(current_user.weak_subjects or []) or "Not specified"
    system_prompt = (
        f"You are an expert NBE FMGE / NExT medical professor in '{mode}'. "
        f"Candidate target exam: {current_user.target_exam}. Priority weak subjects: {weak_list}. "
        "Provide accurate, textbook-grounded medical explanations in Markdown and respond STRICTLY in JSON with keys: "
        "reply (string, markdown formatted), citations (list of objects {source, chapter}), follow_ups (list of 3 short strings)."
    )
    prior_turns = "\n".join(
        f"{m.get('sender', 'user')}: {m.get('text', '')[:300]}"
        for m in (conv.messages or [])[-6:]
    )
    prompt = f"Previous context:\n{prior_turns}\n\nStudent question: {user_text}"

    ai_res = await shared_ai_service.generate_completion(
        prompt=prompt,
        system_prompt=system_prompt,
        application_type="FMGE",
        temperature=0.25,
        max_tokens=1400,
        response_json=True,
    )
    raw = str(ai_res.get("completion", ""))
    try:
        parsed = parse_ai_json(raw)
    except Exception:
        parsed = None
    if isinstance(parsed, dict) and parsed.get("reply"):
        reply = str(parsed["reply"])
        citations = parsed.get("citations") or []
        follow_ups = parsed.get("follow_ups") or []
    else:
        reply = raw.strip()
        citations = []
        follow_ups = []

    updated = list(conv.messages or [])
    updated.append(
        {"sender": "user", "text": user_text, "timestamp": datetime.utcnow().isoformat()}
    )
    updated.append(
        {
            "sender": "tutor",
            "text": reply,
            "citations": citations,
            "follow_ups": follow_ups,
            "timestamp": datetime.utcnow().isoformat(),
        }
    )
    conv.messages = updated
    conv.mode = mode
    conv.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(conv)

    return {
        "success": True,
        "conversation_id": conv.id,
        "reply": reply,
        "citations": citations,
        "follow_ups": follow_ups,
    }


@fmge_tutor_router.post("/chat")
async def tutor_chat(
    payload: TutorChatRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    if not payload.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    return await _run_tutor_completion(
        db=db,
        current_user=current_user,
        user_text=payload.message.strip(),
        mode=payload.mode,
        subject=payload.subject,
        conversation_id=payload.conversation_id,
    )


@fmge_tutor_router.post("/voice")
async def tutor_voice(
    payload: VoiceTutorRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    transcript = (payload.transcript or payload.audio_text or "").strip()
    if not transcript:
        raise HTTPException(
            status_code=400,
            detail="Voice transcript is required. Capture microphone speech via browser SpeechRecognition before sending.",
        )
    return await _run_tutor_completion(
        db=db,
        current_user=current_user,
        user_text=transcript,
        mode=payload.mode,
        subject="Voice Doubt Session",
        conversation_id=payload.conversation_id,
    )


@fmge_tutor_router.post("/image-analysis")
async def analyze_clinical_image_prompt(
    payload: ImageAnalysisRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
):
    description = (payload.findings_description or payload.clinical_context or "").strip()
    if not description:
        raise HTTPException(
            status_code=400,
            detail="Please provide visible image findings or clinical vignette context to analyze.",
        )
    prompt = (
        f"Modality: {payload.modality}\nFindings / Context: {description}\n"
        "Respond strictly in JSON with keys: analysis (string), differential_diagnoses (list of strings), "
        "most_likely_diagnosis (string), high_yield_pearls (list of strings)."
    )
    ai_res = await shared_ai_service.generate_completion(
        prompt=prompt,
        system_prompt="You are an NBE radiology and clinical pathology medical educator.",
        application_type="FMGE",
        temperature=0.2,
        max_tokens=900,
        response_json=True,
    )
    raw = str(ai_res.get("completion", ""))
    try:
        parsed = parse_ai_json(raw)
    except Exception:
        parsed = None
    if not isinstance(parsed, dict):
        parsed = {"analysis": raw.strip(), "differential_diagnoses": [], "high_yield_pearls": []}
    return {"success": True, **parsed}


@fmge_tutor_router.post("/generate-flashcards")
async def generate_flashcards(
    payload: GenerateFlashcardsRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
):
    count = max(1, min(payload.count, 15))
    prompt = (
        f"Create {count} ultra high-yield NBE FMGE flashcards for topic '{payload.topic}' in subject '{payload.subject}'. "
        "Respond strictly in JSON with key 'flashcards' containing a list of objects: "
        "{id, front, back, high_yield_pearl, subject}."
    )
    ai_res = await shared_ai_service.generate_completion(
        prompt=prompt,
        system_prompt="You are an FMGE rapid-revision faculty author.",
        application_type="FMGE",
        temperature=0.25,
        max_tokens=1200,
        response_json=True,
    )
    raw = str(ai_res.get("completion", ""))
    try:
        parsed = parse_ai_json(raw)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI returned an invalid flashcard payload.") from exc
    cards = parsed.get("flashcards", []) if isinstance(parsed, dict) else (parsed if isinstance(parsed, list) else [])
    if not cards:
        raise HTTPException(status_code=502, detail="AI returned an invalid flashcard payload.")
    return {"success": True, "topic": payload.topic, "flashcards": cards}


@fmge_tutor_router.post("/generate-quiz")
async def generate_tutor_quiz(
    payload: GenerateQuizRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
):
    count = max(1, min(payload.count, 10))
    prompt = (
        f"Create {count} NBE FMGE clinical vignette MCQs on '{payload.topic}' ({payload.subject}). "
        "Respond strictly in JSON with key 'questions' containing a list of objects: "
        "{id, question_stem, options (list of 4 strings), correct_option (0-3 int), explanation}."
    )
    ai_res = await shared_ai_service.generate_completion(
        prompt=prompt,
        system_prompt="You are an NBE FMGE question bank item writer.",
        application_type="FMGE",
        temperature=0.25,
        max_tokens=1500,
        response_json=True,
    )
    raw = str(ai_res.get("completion", ""))
    try:
        parsed = parse_ai_json(raw)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI returned an invalid quiz payload.") from exc
    questions = parsed.get("questions", []) if isinstance(parsed, dict) else (parsed if isinstance(parsed, list) else [])
    if not questions:
        raise HTTPException(status_code=502, detail="AI returned an invalid quiz payload.")
    return {"success": True, "topic": payload.topic, "questions": questions}


@fmge_tutor_router.get("/conversations")
def list_conversations(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    convs = (
        db.query(FMGETutorConversation)
        .filter(FMGETutorConversation.user_id == current_user.id)
        .order_by(FMGETutorConversation.updated_at.desc())
        .limit(20)
        .all()
    )
    return {
        "success": True,
        "conversations": [
            {
                "id": c.id,
                "title": c.title,
                "mode": c.mode,
                "subject": c.subject,
                "message_count": len(c.messages or []),
                "messages": c.messages or [],
                "updated_at": c.updated_at.isoformat() if c.updated_at else None,
            }
            for c in convs
        ],
    }
