from datetime import datetime
import json
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...ai.llm_service import shared_ai_service
from ...database import get_db
from ...models_fmge import FMGEClinicalCase, FMGEClinicalSession, FMGEUserProfile
from ...services.openai_service import parse_ai_json
from .fmge_auth import get_fmge_current_user

fmge_cases_router = APIRouter(prefix="/clinical-cases", tags=["FMGE AI Clinical Case Simulator"])


class StartCasePayload(BaseModel):
    case_id: str


class CaseChatPayload(BaseModel):
    message: str


class ExaminePayload(BaseModel):
    system: str


class InvestigationPayload(BaseModel):
    tests: Optional[List[str]] = None
    test_name: Optional[str] = None


class EvaluateCasePayload(BaseModel):
    primary_diagnosis: str
    treatment_plan: str


def _normalize_lab_reports(raw_reports: Any) -> Dict[str, Any]:
    if isinstance(raw_reports, dict):
        return raw_reports
    normalized: Dict[str, Any] = {}
    if isinstance(raw_reports, list):
        for idx, item in enumerate(raw_reports):
            if isinstance(item, dict):
                name = str(item.get("investigation") or item.get("name") or f"Investigation {idx + 1}")
                report_text = item.get("report_text") or ""
                interp = item.get("interpretation") or ""
                normalized[name] = f"{report_text} ({interp})".strip() if interp else report_text or item
            else:
                normalized[str(item)] = "Result available"
    return normalized


def _get_owned_session(db: Session, session_id: str, user_id: str) -> FMGEClinicalSession:
    session = db.query(FMGEClinicalSession).filter(FMGEClinicalSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Clinical simulation session not found.")
    if session.user_id != user_id:
        raise HTTPException(status_code=403, detail="Access denied to this clinical session.")
    return session


@fmge_cases_router.get("/list")
def list_clinical_cases(
    subject: Optional[str] = None,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(FMGEClinicalCase)
    if subject and subject.lower() != "all":
        query = query.filter(FMGEClinicalCase.subject.ilike(f"%{subject}%"))
    cases = query.all()

    user_sessions = (
        db.query(FMGEClinicalSession)
        .filter(FMGEClinicalSession.user_id == current_user.id, FMGEClinicalSession.status == "completed")
        .all()
    )
    scores_by_case: Dict[str, float] = {}
    for s in user_sessions:
        scores_by_case[s.case_id] = max(scores_by_case.get(s.case_id, 0.0), s.score or 0.0)

    return {
        "success": True,
        "cases": [
            {
                "id": c.id,
                "title": c.title,
                "subject": c.subject,
                "organ_system": c.organ_system,
                "difficulty": c.difficulty,
                "is_emergency": bool(c.is_emergency),
                "patient": c.patient,
                "chief_complaint": c.chief_complaint,
                "vitals": c.vitals,
                "high_yield_tag": c.high_yield_tag,
                "completed": c.id in scores_by_case,
                "best_score": scores_by_case.get(c.id),
            }
            for c in cases
        ],
    }


@fmge_cases_router.post("/start")
def start_clinical_case(
    payload: StartCasePayload,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    case = db.query(FMGEClinicalCase).filter(FMGEClinicalCase.id == payload.case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Clinical case not found.")

    session = (
        db.query(FMGEClinicalSession)
        .filter(
            FMGEClinicalSession.user_id == current_user.id,
            FMGEClinicalSession.case_id == case.id,
            FMGEClinicalSession.status == "active",
        )
        .order_by(FMGEClinicalSession.created_at.desc())
        .first()
    )
    if not session:
        patient_name = (case.patient or {}).get("name", "Patient")
        opening = (
            f"Doctor, thank you for seeing me. I am {patient_name}. "
            f"My main problem is: {case.chief_complaint}"
        )
        session = FMGEClinicalSession(
            id=f"cs-{uuid.uuid4().hex[:10]}",
            user_id=current_user.id,
            case_id=case.id,
            chat_history=[{"sender": "patient", "text": opening}],
            examined_systems=[],
            ordered_investigations=[],
            status="active",
        )
        db.add(session)
        db.commit()
        db.refresh(session)

    return {
        "success": True,
        "session_id": session.id,
        "case": {
            "id": case.id,
            "title": case.title,
            "subject": case.subject,
            "organ_system": case.organ_system,
            "difficulty": case.difficulty,
            "is_emergency": bool(case.is_emergency),
            "patient": case.patient,
            "chief_complaint": case.chief_complaint,
            "vitals": case.vitals,
            "available_systems": list((case.exam_findings or {}).keys()),
            "available_investigations": list(_normalize_lab_reports(case.lab_reports).keys()),
            "diagnostic_options": case.diagnostic_options or [],
        },
        "chat_history": session.chat_history or [],
        "examined_systems": session.examined_systems or [],
        "ordered_investigations": session.ordered_investigations or [],
    }


@fmge_cases_router.post("/{id}/chat")
async def chat_with_virtual_patient(
    id: str,
    payload: CaseChatPayload,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    session = _get_owned_session(db, id, current_user.id)
    case = db.query(FMGEClinicalCase).filter(FMGEClinicalCase.id == session.case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case definition not found.")

    user_msg = payload.message.strip()
    if not user_msg:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    system_prompt = (
        "You are roleplaying as a real hospital patient in a medical OSCE / NBE clinical history station. "
        "Respond strictly in first person as the patient (never break character or reveal the diagnosis name). "
        f"Patient profile: {json.dumps(case.patient)}. "
        f"Chief complaint: {case.chief_complaint}. "
        f"Vitals: {json.dumps(case.vitals)}. "
        f"True underlying condition (hidden from student, use only to answer symptoms truthfully): {case.correct_diagnosis}. "
        "Keep answers concise, clinically realistic, and responsive to the doctor's exact question."
    )
    history_snippet = "\n".join(
        f"{m.get('sender', 'user')}: {m.get('text', '')}"
        for m in (session.chat_history or [])[-8:]
    )
    prompt = f"Conversation so far:\n{history_snippet}\nDoctor asks: {user_msg}\nPatient reply:"

    ai_res = await shared_ai_service.generate_completion(
        prompt=prompt,
        system_prompt=system_prompt,
        application_type="FMGE",
        temperature=0.4,
        max_tokens=300,
    )
    reply = str(ai_res.get("completion", "")).strip()

    updated_history = list(session.chat_history or [])
    updated_history.append({"sender": "doctor", "text": user_msg})
    updated_history.append({"sender": "patient", "text": reply})
    session.chat_history = updated_history
    db.commit()

    return {"success": True, "reply": reply, "chat_history": updated_history}


@fmge_cases_router.post("/{id}/examine")
def examine_patient_system(
    id: str,
    payload: ExaminePayload,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    session = _get_owned_session(db, id, current_user.id)
    case = db.query(FMGEClinicalCase).filter(FMGEClinicalCase.id == session.case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case definition not found.")

    exam_map = case.exam_findings or {}
    requested = payload.system.strip()
    matched_key = None
    for k in exam_map:
        if k.lower() == requested.lower() or requested.lower() in k.lower():
            matched_key = k
            break

    finding_text = (
        exam_map[matched_key]
        if matched_key
        else f"No abnormal focal findings recorded on routine {requested} screening."
    )

    examined = list(session.examined_systems or [])
    label = matched_key or requested
    if label not in examined:
        examined.append(label)
        session.examined_systems = examined
        db.commit()

    return {
        "success": True,
        "system": label,
        "findings": finding_text,
        "examined_systems": examined,
    }


@fmge_cases_router.post("/{id}/investigations")
def order_investigations(
    id: str,
    payload: InvestigationPayload,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    session = _get_owned_session(db, id, current_user.id)
    case = db.query(FMGEClinicalCase).filter(FMGEClinicalCase.id == session.case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case definition not found.")

    requested_list = payload.tests or ([] if not payload.test_name else [payload.test_name])
    if not requested_list:
        raise HTTPException(status_code=400, detail="At least one investigation name is required.")

    reports_map = _normalize_lab_reports(case.lab_reports)
    ordered = list(session.ordered_investigations or [])
    returned_reports: Dict[str, Any] = {}

    for test_req in requested_list:
        matched_key = None
        for k in reports_map:
            if k.lower() == test_req.lower() or test_req.lower() in k.lower():
                matched_key = k
                break
        key_name = matched_key or test_req
        returned_reports[key_name] = (
            reports_map[matched_key]
            if matched_key
            else "Within standard physiological reference limits / pending manual interpretation."
        )
        if key_name not in ordered:
            ordered.append(key_name)

    session.ordered_investigations = ordered
    db.commit()

    return {
        "success": True,
        "reports": returned_reports,
        "ordered_investigations": ordered,
    }


@fmge_cases_router.post("/{id}/evaluate")
async def evaluate_clinical_submission(
    id: str,
    payload: EvaluateCasePayload,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    session = _get_owned_session(db, id, current_user.id)
    case = db.query(FMGEClinicalCase).filter(FMGEClinicalCase.id == session.case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Case definition not found.")

    prompt = (
        f"Evaluate this FMGE candidate's clinical case workup and respond strictly in JSON with keys: "
        f"diagnostic_accuracy_score (0-100 int), history_score (0-100 int), exam_score (0-100 int), "
        f"treatment_score (0-100 int), overall_score (0-100 float), diagnosis_correct (bool), "
        f"feedback (string), missed_steps (list of strings), key_takeaways (list of strings).\n\n"
        f"Case Title: {case.title}\n"
        f"Correct Diagnosis: {case.correct_diagnosis}\n"
        f"Expected Learning Points: {json.dumps(case.learning_points or [])}\n"
        f"Candidate Chat Questions Asked: {json.dumps([m.get('text') for m in (session.chat_history or []) if m.get('sender') == 'doctor'])}\n"
        f"Candidate Examined Systems: {json.dumps(session.examined_systems or [])}\n"
        f"Candidate Ordered Investigations: {json.dumps(session.ordered_investigations or [])}\n"
        f"Candidate Submitted Diagnosis: {payload.primary_diagnosis}\n"
        f"Candidate Treatment Plan: {payload.treatment_plan}"
    )
    ai_res = await shared_ai_service.generate_completion(
        prompt=prompt,
        system_prompt="You are a senior NBE clinical examiner evaluating an FMGE medical student.",
        application_type="FMGE",
        temperature=0.2,
        max_tokens=900,
        response_json=True,
    )
    raw = str(ai_res.get("completion", ""))
    eval_data = parse_ai_json(raw)
    if not isinstance(eval_data, dict):
        eval_data = {
            "overall_score": 0.0,
            "diagnosis_correct": case.correct_diagnosis.lower() in payload.primary_diagnosis.lower(),
            "feedback": raw,
            "missed_steps": [],
            "key_takeaways": case.learning_points or [],
        }

    overall_score = float(eval_data.get("overall_score", 0.0))
    session.primary_diagnosis = payload.primary_diagnosis.strip()
    session.treatment_plan = payload.treatment_plan.strip()
    session.score = overall_score
    session.evaluation_json = eval_data
    session.status = "completed"
    session.completed_at = datetime.utcnow()
    db.commit()

    return {
        "success": True,
        "session_id": session.id,
        "overall_score": overall_score,
        "correct_diagnosis": case.correct_diagnosis,
        "learning_points": case.learning_points or [],
        "evaluation": eval_data,
    }


@fmge_cases_router.get("/analytics")
def get_clinical_case_analytics(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    completed = (
        db.query(FMGEClinicalSession)
        .filter(FMGEClinicalSession.user_id == current_user.id, FMGEClinicalSession.status == "completed")
        .order_by(FMGEClinicalSession.completed_at.desc())
        .all()
    )
    avg_score = round(sum(s.score or 0.0 for s in completed) / len(completed), 1) if completed else 0.0
    return {
        "success": True,
        "total_completed": len(completed),
        "average_score_pct": avg_score,
        "sessions": [
            {
                "id": s.id,
                "case_id": s.case_id,
                "submitted_diagnosis": s.primary_diagnosis,
                "score": round(s.score or 0.0, 1),
                "completed_at": s.completed_at.isoformat() if s.completed_at else None,
            }
            for s in completed
        ],
    }
