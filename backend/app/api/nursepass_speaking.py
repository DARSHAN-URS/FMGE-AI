from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
import re
import uuid

from ..database import get_db
from .nursepass_auth import get_current_user
from ..models_nursepass import (
    NursePassUserProfile,
    NursePassSpeakingScenario,
    NursePassSpeakingSession,
    NursePassSpeakingResult,
)
from ..ai.llm_service import shared_ai_service
from ..services.openai_service import parse_ai_json

router = APIRouter(prefix="/api/v1/nursepass/speaking", tags=["NursePass AI Speaking Coach"])


class EvaluateSpeakingRequest(BaseModel):
    scenario_id: int
    transcript_text: str
    audio_duration_secs: Optional[int] = None
    duration_secs: Optional[int] = None


def ensure_speaking_scenarios_seeded(db: Session):
    """Seeds reference OET Nursing Role-Play Cards if empty."""
    if db.query(NursePassSpeakingScenario).count() >= 2:
        return

    sample_scenarios = [
        {
            "title": "Medication Counseling: Insulin Self-Administration for Newly Diagnosed Diabetic Patient",
            "setting": "Outpatient Endocrinology Clinic",
            "patient_name": "Mr. David Miller",
            "patient_age": "54 years old",
            "clinical_situation": "Mr. Miller was diagnosed with Type 2 Diabetes 2 weeks ago. Prescribed Insulin Glargine 15 units daily at bedtime; anxious about injections and hypoglycemia.",
            "candidate_card": """SETTING: Outpatient Endocrinology Clinic
PATIENT: Mr. David Miller (54 years old, newly prescribed Insulin Glargine)
NURSE TASKS:
1. Reassure the patient and acknowledge anxiety about self-injection.
2. Explain long-acting Insulin Glargine purpose and subcutaneous site rotation/90-degree technique.
3. Explain hypoglycemia symptoms and the 15-15 treatment rule.""",
            "interlocutor_card": """PATIENT ROLE: Express fear of needles and low blood sugar episodes while working.""",
            "model_transcript": """Nurse: Good morning, Mr. Miller. I understand starting Insulin Glargine can feel overwhelming. How are you feeling about this step today?""",
        },
        {
            "title": "Post-Operative Discharge Instructions: Knee Replacement Care",
            "setting": "Orthopedic Surgical Ward",
            "patient_name": "Mrs. Margaret Higgins",
            "patient_age": "74 years old",
            "clinical_situation": "POD 5 Right Total Knee Arthroplasty preparing for discharge home; lives alone and worried about stairs and dressings.",
            "candidate_card": """SETTING: Orthopedic Surgical Ward
PATIENT: Mrs. Margaret Higgins (74 years old, POD 5 Right TKA)
NURSE TASKS:
1. Reassure her about home care support and twice-weekly community nurse visits.
2. Explain dry wound care, staple removal on Day 14, and Rivaroxaban DVT prophylaxis.""",
            "interlocutor_card": """PATIENT ROLE: Ask how often the community nurse will visit and when you can bathe.""",
            "model_transcript": """Nurse: Hello Mrs. Higgins. Let's review your home discharge support and twice-weekly community nursing plan.""",
        },
    ]

    for sc in sample_scenarios:
        db.add(
            NursePassSpeakingScenario(
                title=sc["title"],
                setting=sc["setting"],
                patient_name=sc["patient_name"],
                patient_age=sc["patient_age"],
                clinical_situation=sc["clinical_situation"],
                candidate_card_text=sc["candidate_card"],
                interlocutor_card_text=sc["interlocutor_card"],
                model_transcript_text=sc["model_transcript"],
                difficulty="medium",
            )
        )
    db.commit()


@router.get("/scenarios")
def get_speaking_scenarios(db: Session = Depends(get_db)):
    """Fetches reference OET Nursing speaking role-play scenarios."""
    ensure_speaking_scenarios_seeded(db)
    scenarios = db.query(NursePassSpeakingScenario).all()
    return {"status": "success", "scenarios": scenarios}


@router.get("/scenarios/{scenario_id}")
def get_speaking_scenario_detail(scenario_id: int, db: Session = Depends(get_db)):
    """Fetches single speaking role-play scenario."""
    scenario = db.query(NursePassSpeakingScenario).filter(NursePassSpeakingScenario.id == scenario_id).first()
    if not scenario:
        raise HTTPException(status_code=404, detail="Speaking scenario not found")
    return {"status": "success", "scenario": scenario}


@router.post("/evaluate")
async def evaluate_speaking_session(
    req: EvaluateSpeakingRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Evaluates candidate speaking transcript against OET clinical and linguistic criteria via AI."""
    transcript = (req.transcript_text or "").strip()
    if not transcript:
        raise HTTPException(status_code=400, detail="Speaking transcript cannot be empty")

    scenario = db.query(NursePassSpeakingScenario).filter(NursePassSpeakingScenario.id == req.scenario_id).first()
    if not scenario:
        raise HTTPException(status_code=404, detail="Speaking scenario not found")

    words = len(transcript.split())
    duration_secs = max(1, req.audio_duration_secs or req.duration_secs or 180)
    duration_mins = duration_secs / 60.0
    wpm = round(words / duration_mins, 1)

    filler_matches = re.findall(r"\b(um|uh|er|ah|you know|like)\b", transcript.lower())
    fillers = len(filler_matches)

    system_prompt = (
        "You are an OET Nursing Speaking Examiner evaluating a candidate transcript against the role-play tasks "
        "and OET criteria (Clinical Communication 0-5, Relationship Building 0-5, Fluency 0-5, Clarity/Pronunciation "
        "note 0-5, Linguistic Resources 0-5, overall_score_num 0-500, and overall_band_grade).\n"
        'Return STRICT JSON: {"overall_band_grade": "...", "overall_score_num": 360, '
        '"clinical_communication_score": 4.0, "relationship_building_score": 4.0, '
        '"fluency_score": 4.0, "pronunciation_score": 4.0, "linguistic_score": 4.0, '
        '"strengths": ["..."], "improvements": ["..."]}'
    )
    user_prompt = (
        f"Scenario Candidate Card:\n{scenario.candidate_card_text}\n\n"
        f"Speech Metrics: {words} words, {duration_secs}s ({wpm} WPM), {fillers} filler occurrences.\n"
        f"Candidate Transcript:\n{transcript}"
    )

    ai_res = await shared_ai_service.generate_completion(
        prompt=user_prompt,
        system_prompt=system_prompt,
        application_type="NURSEPASS",
        temperature=0.2,
        max_tokens=1100,
        response_json=True,
    )
    raw = str(ai_res.get("completion", ""))
    try:
        parsed = parse_ai_json(raw)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI examiner returned invalid evaluation JSON") from exc
    if not isinstance(parsed, dict) or "overall_score_num" not in parsed:
        raise HTTPException(status_code=502, detail="AI examiner returned incomplete evaluation")

    session_id = f"session_spk_{uuid.uuid4().hex[:12]}"
    grade = str(parsed.get("overall_band_grade") or "Evaluated")
    overall_num = float(parsed["overall_score_num"])

    session = NursePassSpeakingSession(
        id=session_id,
        user_id=current_user.id,
        scenario_id=req.scenario_id,
        mode="practice",
        audio_duration_secs=duration_secs,
        transcript_text=transcript,
        word_count=words,
        words_per_minute=wpm,
        filler_count=fillers,
    )

    result = NursePassSpeakingResult(
        session_id=session_id,
        overall_band_grade=grade,
        overall_score_num=overall_num,
        clinical_communication_score=float(parsed.get("clinical_communication_score", 0.0)),
        relationship_building_score=float(parsed.get("relationship_building_score", 0.0)),
        fluency_score=float(parsed.get("fluency_score", 0.0)),
        pronunciation_score=float(parsed.get("pronunciation_score", 0.0)),
        linguistic_score=float(parsed.get("linguistic_score", 0.0)),
        strengths_json=parsed.get("strengths") or [],
        improvements_json=parsed.get("improvements") or [],
    )

    db.add(session)
    db.add(result)
    db.commit()

    return {
        "status": "success",
        "session_id": session_id,
        "overall_grade": grade,
        "overall_score_num": overall_num,
        "words_per_minute": wpm,
        "filler_count": fillers,
    }


@router.get("/results/{session_id}")
def get_speaking_results(
    session_id: str,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches speaking session evaluation owned by the current user."""
    session = (
        db.query(NursePassSpeakingSession)
        .filter(
            NursePassSpeakingSession.id == session_id,
            NursePassSpeakingSession.user_id == current_user.id,
        )
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail="Speaking session not found")

    scenario = db.query(NursePassSpeakingScenario).filter(NursePassSpeakingScenario.id == session.scenario_id).first()
    result = db.query(NursePassSpeakingResult).filter(NursePassSpeakingResult.session_id == session_id).first()

    return {
        "status": "success",
        "session": session,
        "scenario": scenario,
        "result": result,
    }


@router.get("/history")
def get_user_speaking_history(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches user's past speaking practice sessions."""
    sessions = (
        db.query(NursePassSpeakingSession)
        .filter(NursePassSpeakingSession.user_id == current_user.id)
        .order_by(NursePassSpeakingSession.created_at.desc())
        .all()
    )
    return {"status": "success", "history": sessions}
