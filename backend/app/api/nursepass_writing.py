from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
import uuid

from ..database import get_db
from .nursepass_auth import get_current_user
from ..models_nursepass import (
    NursePassUserProfile,
    NursePassWritingTask,
    NursePassWritingDraft,
    NursePassWritingSubmission,
    NursePassWritingFeedback,
)
from ..ai.llm_service import shared_ai_service
from ..services.openai_service import parse_ai_json

router = APIRouter(prefix="/api/v1/nursepass/writing", tags=["NursePass AI OET Writing Evaluator"])


class SaveDraftRequest(BaseModel):
    task_id: int
    letter_text: str


class SubmitWritingRequest(BaseModel):
    task_id: int
    letter_text: str


class RewriteRequest(BaseModel):
    paragraph_text: str
    target_tone: Optional[str] = None
    style: Optional[str] = None


def ensure_writing_tasks_seeded(db: Session):
    """Seeds reference OET Nursing Referral and Discharge case note tasks if empty."""
    if db.query(NursePassWritingTask).count() >= 2:
        return

    sample_tasks = [
        {
            "title": "Referral Letter: Urgent Cardiology Review for Mr. Arthur Pendelton",
            "type": "referral",
            "patient_name": "Mr. Arthur Pendelton",
            "patient_dob": "14/05/1958 (Age 68)",
            "hospital_no": "HN-90482",
            "diagnosis": "Decompensated Heart Failure & Atrial Fibrillation",
            "notes": """PATIENT DETAILS:
Name: Mr. Arthur Pendelton
DOB: 14/05/1958 (Age 68)
Hospital No: HN-90482
PRIMARY DIAGNOSIS: Acute Decompensated Heart Failure (NYHA Class III) with Rapid Atrial Fibrillation.
MEDICAL HISTORY: Hypertension (Perindopril 4mg daily), Type 2 Diabetes (Metformin 500mg BD), Hypercholesterolemia (Atorvastatin 20mg nocte).
PROGRESS: Admitted 22/07/2026 with dyspnea, +2 pedal edema, HR 118 bpm, SpO2 91%. Treated with IV Furosemide 40mg BD, Digoxin 0.25mg daily. Weight reduced by 3.8 kg (now 82.4 kg). SpO2 98% on room air, HR 74 bpm.
REFERRAL TASK: Write a referral letter to Dr. Julian Sterling, Consultant Cardiologist, requesting outpatient review in 2 weeks with echocardiogram and daily weight/low-sodium (<2g/day) adherence monitoring.""",
            "model_letter": """Dr. Julian Sterling
Consultant Cardiologist
St. Vincent's Heart Center
Melbourne VIC

Re: Mr. Arthur Pendelton, DOB: 14/05/1958

Dear Dr. Sterling,

I am writing to refer Mr. Arthur Pendelton, a 68-year-old patient treated for acute decompensated heart failure and atrial fibrillation, for outpatient cardiology review in two weeks.

Upon admission, Mr. Pendelton presented with severe dyspnea, bilateral pedal edema, and tachycardia (HR 118 bpm). Following inpatient diuresis with intravenous Furosemide and rate control with Digoxin, his condition stabilized, with a 3.8 kg fluid reduction, HR 74 bpm, and 98% oxygen saturation on room air.

He continues Perindopril 4mg daily, Metformin 500mg BD, and Atorvastatin 20mg nocte, and has been advised on a low-sodium diet and daily morning weight monitoring. Please arrange an echocardiogram and ongoing rate-control review.

Yours sincerely,

Registered Nurse""",
        },
        {
            "title": "Discharge Letter: Community Nursing Care for Mrs. Margaret Higgins",
            "type": "discharge",
            "patient_name": "Mrs. Margaret Higgins",
            "patient_dob": "03/11/1951 (Age 74)",
            "hospital_no": "HN-77120",
            "diagnosis": "Right Total Knee Arthroplasty (TKA)",
            "notes": """PATIENT DETAILS:
Name: Mrs. Margaret Higgins
DOB: 03/11/1951 (Age 74)
Hospital No: HN-77120
PRIMARY SURGERY: Elective Right Total Knee Arthroplasty.
CLINICAL PROGRESS: Uncomplicated surgery, clean intact wound with staples (removal due Post-Op Day 14 on 08/08/2026). Mobilizing with 4-wheel frame under physiotherapy. Meds: Paracetamol 1g QID, Oxycodone PRN, Rivaroxaban 10mg daily x 14 days.
DISCHARGE TASK: Write a letter to Ms. Sarah Jenkins, Nurse Manager, Sunshine Community Nursing Services, requesting twice-weekly home visits for wound inspection, DVT prophylaxis monitoring, and staple removal on 08/08/2026.""",
            "model_letter": """Ms. Sarah Jenkins
Nurse Manager
Sunshine Community Nursing Services

Re: Mrs. Margaret Higgins, DOB: 03/11/1951

Dear Ms. Jenkins,

I am writing to request community nursing follow-up for Mrs. Margaret Higgins, aged 74, following an uncomplicated right total knee arthroplasty.

She is currently mobilizing safely with a four-wheel frame on oral Paracetamol 1g QID, PRN Oxycodone, and Rivaroxaban 10mg daily for 14 days. Her surgical incision remains clean and intact with staples.

Kindly arrange twice-weekly home visits to monitor wound healing and anticoagulation adherence, with staple removal scheduled for 08 August 2026.

Yours sincerely,

Staff Nurse""",
        },
    ]

    for task in sample_tasks:
        db.add(
            NursePassWritingTask(
                title=task["title"],
                task_type=task["type"],
                patient_name=task["patient_name"],
                patient_dob=task["patient_dob"],
                hospital_no=task["hospital_no"],
                diagnosis=task["diagnosis"],
                case_notes_text=task["notes"],
                model_letter_text=task["model_letter"],
                difficulty="medium",
            )
        )
    db.commit()


@router.get("/tasks")
def get_writing_tasks(db: Session = Depends(get_db)):
    """Fetches reference OET Nursing writing tasks."""
    ensure_writing_tasks_seeded(db)
    tasks = db.query(NursePassWritingTask).all()
    return {"status": "success", "tasks": tasks}


@router.get("/tasks/{task_id}")
def get_writing_task_detail(task_id: int, db: Session = Depends(get_db)):
    """Fetches single writing task detail."""
    task = db.query(NursePassWritingTask).filter(NursePassWritingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Writing task not found")
    return {"status": "success", "task": task}


@router.post("/drafts")
def save_writing_draft(
    req: SaveDraftRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Saves or updates student writing draft in DB."""
    words = len(req.letter_text.strip().split()) if req.letter_text else 0
    draft = (
        db.query(NursePassWritingDraft)
        .filter(
            NursePassWritingDraft.user_id == current_user.id,
            NursePassWritingDraft.task_id == req.task_id,
        )
        .first()
    )
    if not draft:
        draft = NursePassWritingDraft(
            user_id=current_user.id,
            task_id=req.task_id,
            letter_text=req.letter_text,
            word_count=words,
        )
        db.add(draft)
    else:
        draft.letter_text = req.letter_text
        draft.word_count = words

    db.commit()
    db.refresh(draft)
    return {
        "status": "success",
        "draft_id": str(draft.id),
        "message": "Draft saved",
        "word_count": words,
    }


@router.post("/evaluate")
async def evaluate_writing_submission(
    req: SubmitWritingRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Evaluates candidate OET letter against official OET Nursing criteria using configured AI."""
    if not req.letter_text.strip():
        raise HTTPException(status_code=400, detail="Letter text cannot be empty")

    task = db.query(NursePassWritingTask).filter(NursePassWritingTask.id == req.task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Writing task not found")

    words = len(req.letter_text.strip().split())
    system_prompt = (
        "You are a certified OET Nursing Writing Assessor. Grade the candidate's letter strictly against the "
        "official OET assessment criteria: Purpose (0-3), Content (0-7), Conciseness & Clarity / Genre (0-7), "
        "Organization & Layout (0-7), and Language (0-7), plus overall_score_num (0-500) and overall_band_grade "
        "(e.g., 'Grade A (High Pass)', 'Grade B (Pass)', 'Grade C+ (Borderline)', 'Grade C').\n"
        "Identify real grammatical/clinical phrasing issues strictly present in the submitted letter.\n"
        'Return STRICT JSON: {"overall_band_grade": "...", "overall_score_num": 360, '
        '"purpose_score": 2.5, "content_score": 5.5, "organization_score": 5.5, '
        '"genre_score": 5.5, "language_score": 5.0, '
        '"grammar_errors": [{"original": "...", "correction": "...", "explanation": "..."}], '
        '"improved_letter_text": "...", "ai_summary_text": "..."}'
    )
    user_prompt = (
        f"Case Notes:\n{task.case_notes_text}\n\n"
        f"Submitted Word Count: {words}\n"
        f"Candidate Letter:\n{req.letter_text}"
    )

    ai_res = await shared_ai_service.generate_completion(
        prompt=user_prompt,
        system_prompt=system_prompt,
        application_type="NURSEPASS",
        temperature=0.2,
        max_tokens=1600,
        response_json=True,
    )
    raw = str(ai_res.get("completion", ""))
    try:
        parsed = parse_ai_json(raw)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI assessor returned invalid evaluation JSON") from exc
    if not isinstance(parsed, dict) or "overall_score_num" not in parsed:
        raise HTTPException(status_code=502, detail="AI assessor returned incomplete evaluation payload")

    sub_id = f"sub_oet_{uuid.uuid4().hex[:12]}"
    overall_num = float(parsed["overall_score_num"])
    grade = str(parsed.get("overall_band_grade") or "Evaluated")

    submission = NursePassWritingSubmission(
        id=sub_id,
        user_id=current_user.id,
        task_id=req.task_id,
        letter_text=req.letter_text,
        word_count=words,
        overall_band_grade=grade,
        overall_score_num=overall_num,
        purpose_score=float(parsed.get("purpose_score", 0.0)),
        content_score=float(parsed.get("content_score", 0.0)),
        organization_score=float(parsed.get("organization_score", 0.0)),
        genre_score=float(parsed.get("genre_score", 0.0)),
        language_score=float(parsed.get("language_score", 0.0)),
    )

    feedback = NursePassWritingFeedback(
        submission_id=sub_id,
        grammar_errors_json=parsed.get("grammar_errors") or [],
        sentence_highlights_json=[],
        improved_letter_text=str(parsed.get("improved_letter_text") or req.letter_text),
        ai_summary_text=str(parsed.get("ai_summary_text") or ""),
    )

    db.add(submission)
    db.add(feedback)
    db.commit()

    return {
        "status": "success",
        "submission_id": sub_id,
        "overall_grade": grade,
        "overall_score_num": overall_num,
        "word_count": words,
    }


@router.get("/submissions/{submission_id}")
def get_submission_feedback(
    submission_id: str,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches detailed evaluation summary owned by current user."""
    sub = (
        db.query(NursePassWritingSubmission)
        .filter(
            NursePassWritingSubmission.id == submission_id,
            NursePassWritingSubmission.user_id == current_user.id,
        )
        .first()
    )
    if not sub:
        raise HTTPException(status_code=404, detail="Submission not found")

    task = db.query(NursePassWritingTask).filter(NursePassWritingTask.id == sub.task_id).first()
    feedback = db.query(NursePassWritingFeedback).filter(NursePassWritingFeedback.submission_id == submission_id).first()

    return {
        "status": "success",
        "submission": sub,
        "task": task,
        "feedback": feedback,
    }


@router.post("/rewrite-paragraph")
async def rewrite_paragraph_assistant(
    req: RewriteRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
):
    """AI assistant for rewriting a clinical referral paragraph via configured LLM."""
    text = (req.paragraph_text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Paragraph text cannot be empty")

    tone = req.target_tone or req.style or "professional_clinical"
    system_prompt = (
        "You are an OET Nursing writing coach. Rewrite the candidate paragraph into clear, accurate, "
        f"'{tone}' medical referral prose while preserving all clinical facts.\n"
        'Return STRICT JSON: {"improved_text": "...", "reasoning": "..."}'
    )
    ai_res = await shared_ai_service.generate_completion(
        prompt=text,
        system_prompt=system_prompt,
        application_type="NURSEPASS",
        temperature=0.3,
        max_tokens=700,
        response_json=True,
    )
    raw = str(ai_res.get("completion", ""))
    try:
        parsed = parse_ai_json(raw)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI rewrite service returned invalid JSON") from exc
    improved = str(parsed.get("improved_text") or "").strip() if isinstance(parsed, dict) else ""
    if not improved:
        raise HTTPException(status_code=502, detail="AI rewrite service returned empty text")

    return {
        "status": "success",
        "original_text": text,
        "improved_text": improved,
        "reasoning": parsed.get("reasoning") or "",
        "tone": tone,
    }


@router.get("/history")
def get_user_writing_history(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches student's past OET writing submissions."""
    subs = (
        db.query(NursePassWritingSubmission)
        .filter(NursePassWritingSubmission.user_id == current_user.id)
        .order_by(NursePassWritingSubmission.submitted_at.desc())
        .all()
    )
    return {"status": "success", "history": subs}
