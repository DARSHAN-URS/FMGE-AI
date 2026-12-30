from datetime import datetime
import json
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...database import get_db
from ...models_fmge import (
    FMGEClinicalSession,
    FMGEImageAnnotation,
    FMGEInstitutionStudent,
    FMGEMockSession,
    FMGEQuestionAttempt,
    FMGESubject,
    FMGEUserProfile,
)
from .fmge_auth import get_fmge_current_user, require_fmge_role

fmge_analytics_router = APIRouter(prefix="/analytics", tags=["FMGE AI Performance Analytics"])


class PredictPassRequest(BaseModel):
    extra_hours_per_day: float = 1.0
    extra_qbank_per_week: int = 100
    extra_mocks: int = 2
    target_daily_hours: Optional[float] = None
    target_mocks_count: Optional[int] = None


def _compute_baseline_metrics(db: Session, user_id: str) -> Dict[str, float]:
    attempts = db.query(FMGEQuestionAttempt).filter(FMGEQuestionAttempt.user_id == user_id).all()
    completed_mocks = (
        db.query(FMGEMockSession)
        .filter(FMGEMockSession.user_id == user_id, FMGEMockSession.status == "completed")
        .all()
    )
    correct_q = sum(1 for a in attempts if a.is_correct)
    q_acc = (correct_q / len(attempts)) * 100.0 if attempts else 0.0

    if completed_mocks:
        avg_mock_pct = sum(
            (m.calculated_score / max(m.max_marks or 1, 1)) * 100.0 for m in completed_mocks
        ) / len(completed_mocks)
        predicted_marks = round((avg_mock_pct / 100.0) * 300.0)
        blended_pct = avg_mock_pct * 0.7 + (q_acc * 0.3 if attempts else 0.0)
    elif attempts:
        predicted_marks = round((q_acc / 100.0) * 300.0)
        blended_pct = q_acc
    else:
        predicted_marks = 0
        blended_pct = 0.0

    if predicted_marks == 0 and not attempts and not completed_mocks:
        pass_prob = 0.0
    else:
        # Logistic-like ramp centered on 150/300 NBE passing mark
        pass_prob = round(max(5.0, min(98.0, 50.0 + (predicted_marks - 150) * 0.65)), 1)

    return {
        "total_attempts": float(len(attempts)),
        "qbank_accuracy_pct": round(q_acc, 1),
        "mocks_completed": float(len(completed_mocks)),
        "predicted_marks": float(predicted_marks),
        "pass_probability_pct": pass_prob,
        "blended_pct": round(blended_pct, 1),
    }


@fmge_analytics_router.get("/overview")
def get_analytics_overview(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    m = _compute_baseline_metrics(db, current_user.id)
    attempts = db.query(FMGEQuestionAttempt).filter(FMGEQuestionAttempt.user_id == current_user.id).all()
    mocks = (
        db.query(FMGEMockSession)
        .filter(FMGEMockSession.user_id == current_user.id, FMGEMockSession.status == "completed")
        .order_by(FMGEMockSession.submitted_at.asc())
        .all()
    )

    by_subj: Dict[str, Dict[str, int]] = {}
    for a in attempts:
        b = by_subj.setdefault(a.subject, {"correct": 0, "total": 0})
        b["total"] += 1
        if a.is_correct:
            b["correct"] += 1

    weak_subjects = [
        subj for subj, counts in by_subj.items()
        if counts["total"] >= 1 and (counts["correct"] / counts["total"]) < 0.6
    ]
    strong_subjects = [
        subj for subj, counts in by_subj.items()
        if counts["total"] >= 1 and (counts["correct"] / counts["total"]) >= 0.75
    ]

    return {
        "success": True,
        "overview": {
            "total_questions_solved": int(m["total_attempts"]),
            "qbank_accuracy_pct": m["qbank_accuracy_pct"],
            "mocks_completed": int(m["mocks_completed"]),
            "predicted_score": int(m["predicted_marks"]),
            "max_score": 300,
            "pass_cutoff": 150,
            "pass_probability_pct": m["pass_probability_pct"],
            "weak_subjects": weak_subjects,
            "strong_subjects": strong_subjects,
            "score_trend": [
                {
                    "title": mk.title,
                    "score": mk.calculated_score,
                    "max_marks": mk.max_marks,
                    "pct": round((mk.calculated_score / max(mk.max_marks or 1, 1)) * 100.0, 1),
                    "date": mk.submitted_at.strftime("%Y-%m-%d") if mk.submitted_at else "",
                }
                for mk in mocks
            ],
        },
    }


@fmge_analytics_router.post("/predict-pass")
def predict_pass_probability(
    payload: PredictPassRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    m = _compute_baseline_metrics(db, current_user.id)
    base_marks = int(m["predicted_marks"])
    base_prob = float(m["pass_probability_pct"])

    extra_hrs = max(0.0, payload.target_daily_hours if payload.target_daily_hours is not None else payload.extra_hours_per_day)
    extra_mocks = max(0, payload.target_mocks_count if payload.target_mocks_count is not None else payload.extra_mocks)
    qbank_boost = min(22.0, (max(0, payload.extra_qbank_per_week) / 100.0) * 4.5)
    hours_boost = min(18.0, extra_hrs * 5.0)
    mock_boost = min(15.0, extra_mocks * 3.5)

    projected_gain = int(round(qbank_boost + hours_boost + mock_boost)) if (m["total_attempts"] > 0 or m["mocks_completed"] > 0) else 0
    simulated_marks = min(300, base_marks + projected_gain)
    simulated_prob = (
        round(max(base_prob, min(99.0, 50.0 + (simulated_marks - 150) * 0.65)), 1)
        if simulated_marks > 0
        else 0.0
    )

    return {
        "success": True,
        "current_marks": base_marks,
        "current_probability": base_prob,
        "simulated_marks": simulated_marks,
        "simulated_probability": simulated_prob,
        "projected_gain_marks": projected_gain,
        "note": (
            "Projection modeled from your persisted QBank and Mock attempts."
            if (m["total_attempts"] > 0 or m["mocks_completed"] > 0)
            else "Complete at least one QBank question or mock test to establish a personal baseline."
        ),
    }


@fmge_analytics_router.get("/subject-breakdown")
def get_subject_matrix(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    subjects = db.query(FMGESubject).order_by(FMGESubject.weightage_qs.desc()).all()
    attempts = db.query(FMGEQuestionAttempt).filter(FMGEQuestionAttempt.user_id == current_user.id).all()

    by_sub: Dict[str, Dict[str, int]] = {}
    for a in attempts:
        b = by_sub.setdefault(a.subject, {"attempted": 0, "correct": 0, "time_sum": 0})
        b["attempted"] += 1
        b["time_sum"] += a.time_taken_seconds or 0
        if a.is_correct:
            b["correct"] += 1

    matrix = []
    for sub in subjects:
        s = by_sub.get(sub.name, {"attempted": 0, "correct": 0, "time_sum": 0})
        acc = round((s["correct"] / s["attempted"]) * 100.0, 1) if s["attempted"] else 0.0
        avg_sec = round(s["time_sum"] / s["attempted"], 1) if s["attempted"] else 0.0
        status = "Not Started"
        if s["attempted"] > 0:
            status = "Strong" if acc >= 75.0 else ("Developing" if acc >= 55.0 else "Needs Focus")
        matrix.append(
            {
                "subject": sub.name,
                "category": sub.category,
                "weightage_qs": sub.weightage_qs,
                "attempted": s["attempted"],
                "correct": s["correct"],
                "accuracy_pct": acc,
                "avg_seconds": avg_sec,
                "status": status,
            }
        )

    return {"success": True, "subjects": matrix}


@fmge_analytics_router.get("/clinical-and-image")
def get_clinical_and_image_analytics(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    cases = (
        db.query(FMGEClinicalSession)
        .filter(FMGEClinicalSession.user_id == current_user.id, FMGEClinicalSession.status == "completed")
        .all()
    )
    annotations = (
        db.query(FMGEImageAnnotation)
        .filter(FMGEImageAnnotation.user_id == current_user.id)
        .all()
    )
    avg_case = round(sum(c.score or 0.0 for c in cases) / len(cases), 1) if cases else 0.0
    avg_img = round(sum(a.accuracy_pct or 0.0 for a in annotations) / len(annotations), 1) if annotations else 0.0

    return {
        "success": True,
        "clinical_cases_completed": len(cases),
        "clinical_average_score_pct": avg_case,
        "image_annotations_completed": len(annotations),
        "image_localization_accuracy_pct": avg_img,
    }


@fmge_analytics_router.get("/recommendations")
def get_analytics_recommendations(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    m = _compute_baseline_metrics(db, current_user.id)
    attempts = db.query(FMGEQuestionAttempt).filter(FMGEQuestionAttempt.user_id == current_user.id).all()

    recs = []
    if not attempts:
        recs.append(
            {
                "id": "rec-start-qbank",
                "priority": "High",
                "title": "Complete Baseline QBank Assessment",
                "reason": "Solve at least 20 clinical vignette questions so the engine can measure subject mastery.",
                "action_url": "/qbank",
            }
        )
    else:
        by_sub: Dict[str, List[bool]] = {}
        for a in attempts:
            by_sub.setdefault(a.subject, []).append(bool(a.is_correct))
        weakest = sorted(
            by_sub.items(),
            key=lambda kv: (sum(1 for x in kv[1] if x) / len(kv[1])),
        )
        for subj, vals in weakest[:2]:
            acc = round((sum(1 for x in vals if x) / len(vals)) * 100.0, 1)
            if acc < 75.0:
                recs.append(
                    {
                        "id": f"rec-sub-{subj}",
                        "priority": "High" if acc < 55.0 else "Medium",
                        "title": f"Targeted Revision: {subj}",
                        "reason": f"Current accuracy in {subj} is {acc}% across {len(vals)} attempts.",
                        "action_url": "/qbank",
                    }
                )

    if int(m["mocks_completed"]) == 0:
        recs.append(
            {
                "id": "rec-mock",
                "priority": "Medium",
                "title": "Attempt Timed NBE CBT Mock Exam",
                "reason": "Establish exam-speed pacing and full-length pass prediction metrics.",
                "action_url": "/mocks",
            }
        )

    return {"success": True, "recommendations": recs}


@fmge_analytics_router.get("/reports/download")
def download_analytics_report(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    overview = get_analytics_overview(current_user=current_user, db=db)["overview"]
    subjects = get_subject_matrix(current_user=current_user, db=db)["subjects"]
    payload = {
        "generated_at": datetime.utcnow().isoformat(),
        "student_name": current_user.full_name,
        "email": current_user.email,
        "medical_college": current_user.medical_college,
        "target_exam": current_user.target_exam,
        "summary": overview,
        "subject_matrix": subjects,
    }
    return {
        "success": True,
        "filename": f"fmge_performance_report_{datetime.utcnow().strftime('%Y%m%d')}.json",
        "mime_type": "application/json",
        "report": payload,
        "serialized_json": json.dumps(payload, indent=2),
    }


@fmge_analytics_router.get("/faculty")
def get_faculty_cohort_analytics(
    current_user: FMGEUserProfile = Depends(require_fmge_role(["faculty", "institution_admin", "platform_admin"])),
    db: Session = Depends(get_db),
):
    students = db.query(FMGEInstitutionStudent).all()
    student_ids = [s.user_id for s in students if s.user_id]
    mocks = (
        db.query(FMGEMockSession)
        .filter(FMGEMockSession.user_id.in_(student_ids), FMGEMockSession.status == "completed")
        .all()
        if student_ids
        else []
    )
    avg_pct = (
        round(
            sum((m.calculated_score / max(m.max_marks or 1, 1)) * 100.0 for m in mocks) / len(mocks),
            1,
        )
        if mocks
        else 0.0
    )
    return {
        "success": True,
        "total_roster_students": len(students),
        "mocks_evaluated": len(mocks),
        "cohort_average_pct": avg_pct,
    }


@fmge_analytics_router.get("/country-gap-analysis")
def get_country_gap_analysis(
    country: Optional[str] = None,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    target_country = country or current_user.country_of_study or "All Regions"
    subjects = db.query(FMGESubject).all()
    attempts = db.query(FMGEQuestionAttempt).filter(FMGEQuestionAttempt.user_id == current_user.id).all()

    user_sub_acc: Dict[str, float] = {}
    grouped: Dict[str, List[bool]] = {}
    for a in attempts:
        grouped.setdefault(a.subject, []).append(bool(a.is_correct))
    for subj, vals in grouped.items():
        user_sub_acc[subj] = round((sum(1 for x in vals if x) / len(vals)) * 100.0, 1)

    focus_areas = [
        {
            "subject": s.name,
            "weightage_qs": s.weightage_qs,
            "your_accuracy_pct": user_sub_acc.get(s.name, 0.0),
            "target_benchmark_pct": 65.0,
            "gap_pct": round(max(0.0, 65.0 - user_sub_acc.get(s.name, 0.0)), 1),
        }
        for s in subjects
        if s.weightage_qs >= 15
    ]

    return {
        "success": True,
        "country": target_country,
        "focus_areas": focus_areas,
        "summary": (
            f"Gap comparison against NBE 50% passing threshold for {target_country} curriculum priorities."
        ),
    }
