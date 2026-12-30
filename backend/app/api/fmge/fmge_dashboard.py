from datetime import datetime
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...database import get_db
from ...models_fmge import (
    FMGEBookmark,
    FMGECertificate,
    FMGEClinicalCase,
    FMGEClinicalSession,
    FMGEMockSession,
    FMGENote,
    FMGEPlannerTask,
    FMGEQuestion,
    FMGEQuestionAttempt,
    FMGESubject,
    FMGESubscription,
    FMGEUserProfile,
)
from .fmge_auth import get_fmge_current_user

fmge_dashboard_router = APIRouter(prefix="/dashboard", tags=["FMGE AI Student Dashboard"])


class ToggleTaskPayload(BaseModel):
    task_id: str
    completed: bool


class BookmarkCreatePayload(BaseModel):
    item_id: str
    item_type: str = "question"
    title: str
    subject: str = "General Medicine"


class NoteCreatePayload(BaseModel):
    title: str
    content: str
    tags: List[str] = []
    subject: str = "General Medicine"
    is_pinned: bool = False


def _compute_streak_days(dates: List[datetime]) -> int:
    if not dates:
        return 0
    unique_days = sorted({d.date() for d in dates}, reverse=True)
    today = datetime.utcnow().date()
    if (today - unique_days[0]).days > 1:
        return 0
    streak = 1
    for i in range(1, len(unique_days)):
        if (unique_days[i - 1] - unique_days[i]).days == 1:
            streak += 1
        else:
            break
    return streak


@fmge_dashboard_router.get("/overview")
def get_dashboard_overview(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    sub = db.query(FMGESubscription).filter(FMGESubscription.user_id == current_user.id).first()
    attempts = (
        db.query(FMGEQuestionAttempt)
        .filter(FMGEQuestionAttempt.user_id == current_user.id)
        .order_by(FMGEQuestionAttempt.created_at.desc())
        .all()
    )
    mocks = (
        db.query(FMGEMockSession)
        .filter(FMGEMockSession.user_id == current_user.id)
        .order_by(FMGEMockSession.created_at.desc())
        .all()
    )
    completed_mocks = [m for m in mocks if m.status == "completed"]
    clinical_sessions = (
        db.query(FMGEClinicalSession)
        .filter(FMGEClinicalSession.user_id == current_user.id, FMGEClinicalSession.status == "completed")
        .order_by(FMGEClinicalSession.completed_at.desc())
        .all()
    )
    tasks = (
        db.query(FMGEPlannerTask)
        .filter(FMGEPlannerTask.user_id == current_user.id)
        .order_by(FMGEPlannerTask.scheduled_date.asc())
        .limit(8)
        .all()
    )

    total_qbank = db.query(FMGEQuestion).count()
    total_subjects = db.query(FMGESubject).count()

    correct_q = sum(1 for a in attempts if a.is_correct)
    subject_mastery_pct = round((correct_q / len(attempts)) * 100.0, 1) if attempts else 0.0

    clinical_scores = [c.score for c in clinical_sessions if c.score is not None]
    clinical_reasoning_pct = (
        round(sum(clinical_scores) / len(clinical_scores), 1) if clinical_scores else 0.0
    )

    avg_q_secs = (
        sum(a.time_taken_seconds or 0 for a in attempts) / len(attempts) if attempts else 0.0
    )
    if attempts:
        # Target NBE pace is 50 seconds/question
        time_management_pct = round(max(0.0, min(100.0, (50.0 / max(avg_q_secs, 25.0)) * 100.0)), 1)
    else:
        time_management_pct = 0.0

    if completed_mocks:
        latest_mock = completed_mocks[0]
        scaled_300 = round(
            (latest_mock.calculated_score / max(latest_mock.max_marks or 1, 1)) * 300
        )
        overall_pct = round((scaled_300 / 300.0) * 100.0, 1)
    elif attempts:
        scaled_300 = round((subject_mastery_pct / 100.0) * 300)
        overall_pct = subject_mastery_pct
    else:
        scaled_300 = 0
        overall_pct = 0.0

    attempted_subjects = {a.subject for a in attempts}
    activity_dates = [a.created_at for a in attempts if a.created_at] + [
        m.created_at for m in completed_mocks if m.created_at
    ]
    streak_days = _compute_streak_days(activity_dates)

    recent_activities = []
    for m in completed_mocks[:3]:
        recent_activities.append(
            {
                "id": f"act-mock-{m.id}",
                "title": f"{m.title} Evaluated",
                "meta": f"Score: {m.calculated_score}/{m.max_marks} ({'PASSED' if m.passed else 'NEEDS REVIEW'})",
                "time": m.submitted_at.strftime("%d %b %H:%M") if m.submitted_at else "Completed",
                "type": "mock",
            }
        )
    for c in clinical_sessions[:2]:
        recent_activities.append(
            {
                "id": f"act-case-{c.id}",
                "title": f"Clinical Case: {c.primary_diagnosis or c.case_id}",
                "meta": f"Score: {round(c.score or 0.0, 1)}%",
                "time": c.completed_at.strftime("%d %b %H:%M") if c.completed_at else "Completed",
                "type": "case",
            }
        )
    if attempts and len(recent_activities) < 5:
        recent_activities.append(
            {
                "id": f"act-qb-{attempts[0].id}",
                "title": f"QBank Practice: {attempts[0].subject}",
                "meta": f"Latest answer {'Correct' if attempts[0].is_correct else 'Incorrect'}",
                "time": attempts[0].created_at.strftime("%d %b %H:%M") if attempts[0].created_at else "Recent",
                "type": "qbank",
            }
        )

    ai_recommendations = []
    if current_user.weak_subjects:
        first_weak = current_user.weak_subjects[0]
        ai_recommendations.append(
            {
                "id": "rec-weak",
                "title": f"Practice {first_weak} High-Yield QBank",
                "reason": f"{first_weak} is flagged as a priority focus area in your profile.",
                "action_url": "/qbank",
            }
        )
    if not completed_mocks:
        ai_recommendations.append(
            {
                "id": "rec-first-mock",
                "title": "Take Your Baseline Mock Assessment",
                "reason": "Complete your first timed mock to calibrate your predicted FMGE score.",
                "action_url": "/mocks",
            }
        )
    elif scaled_300 < 150:
        ai_recommendations.append(
            {
                "id": "rec-planner",
                "title": "Generate Targeted Revision Plan",
                "reason": "Projected score is below the 150/300 NBE passing cutoff.",
                "action_url": "/planner",
            }
        )
    else:
        ai_recommendations.append(
            {
                "id": "rec-ibq",
                "title": "Sharpen Image-Based Diagnostics",
                "reason": "Practice radiology and pathology localization cases to widen your score margin.",
                "action_url": "/images",
            }
        )

    return {
        "success": True,
        "student": {
            "name": current_user.full_name,
            "medical_college": current_user.medical_college or "Not specified",
            "country": current_user.country_of_study or "Not specified",
            "target_exam": current_user.target_exam or "FMGE Dec 2026",
            "days_until_exam": 90,
            "study_streak_days": streak_days,
            "daily_motivation": "Track every question and review every mistake to cross 150/300 with confidence.",
            "subscription_plan": sub.plan_id if sub else "free",
        },
        "readiness_score": {
            "overall_pct": overall_pct,
            "subject_mastery_pct": subject_mastery_pct,
            "clinical_reasoning_pct": clinical_reasoning_pct,
            "time_management_pct": time_management_pct,
            "estimated_marks": f"{scaled_300} / 300",
            "cutoff_met": scaled_300 >= 150,
            "trend": f"{len(attempts)} Qs solved" if attempts else "No attempts yet",
        },
        "daily_targets": [
            {
                "id": t.id,
                "title": t.title,
                "subtitle": f"{t.subject} • {t.priority} Priority",
                "estimated_mins": t.estimated_mins,
                "completed": bool(t.completed),
            }
            for t in tasks
        ],
        "overall_progress": {
            "questions_solved": len(attempts),
            "total_qbank": total_qbank,
            "mock_tests_completed": len(completed_mocks),
            "total_mocks": max(len(mocks), 1),
            "subjects_completed": len(attempted_subjects),
            "total_subjects": total_subjects,
            "course_completion_pct": round((len(attempted_subjects) / max(total_subjects, 1)) * 100.0),
        },
        "recent_activities": recent_activities,
        "ai_recommendations": ai_recommendations,
    }


@fmge_dashboard_router.post("/toggle-task")
def toggle_daily_task(
    payload: ToggleTaskPayload,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    task = (
        db.query(FMGEPlannerTask)
        .filter(FMGEPlannerTask.id == payload.task_id, FMGEPlannerTask.user_id == current_user.id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Planner task not found.")
    task.completed = bool(payload.completed)
    task.completed_at = datetime.utcnow() if payload.completed else None
    db.commit()
    return {"success": True, "task_id": task.id, "completed": bool(task.completed)}


@fmge_dashboard_router.get("/clinical-cases")
def get_dashboard_clinical_cases(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    cases = db.query(FMGEClinicalCase).all()
    sessions = (
        db.query(FMGEClinicalSession)
        .filter(FMGEClinicalSession.user_id == current_user.id)
        .all()
    )
    best_by_case = {}
    for s in sessions:
        if s.status == "completed":
            prev = best_by_case.get(s.case_id, 0.0)
            best_by_case[s.case_id] = max(prev, s.score or 0.0)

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
                "completed": c.id in best_by_case,
                "best_score": best_by_case.get(c.id),
            }
            for c in cases
        ],
    }


@fmge_dashboard_router.get("/bookmarks")
def list_bookmarks(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(FMGEBookmark)
        .filter(FMGEBookmark.user_id == current_user.id)
        .order_by(FMGEBookmark.created_at.desc())
        .all()
    )
    return {
        "success": True,
        "bookmarks": [
            {
                "id": b.id,
                "item_id": b.item_id,
                "item_type": b.item_type,
                "title": b.title,
                "subject": b.subject,
                "created_at": b.created_at.isoformat() if b.created_at else None,
            }
            for b in rows
        ],
    }


@fmge_dashboard_router.post("/bookmarks")
def create_bookmark(
    payload: BookmarkCreatePayload,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(FMGEBookmark)
        .filter(
            FMGEBookmark.user_id == current_user.id,
            FMGEBookmark.item_id == payload.item_id,
            FMGEBookmark.item_type == payload.item_type,
        )
        .first()
    )
    if existing:
        return {"success": True, "bookmark": {"id": existing.id, "item_id": existing.item_id}}

    bm = FMGEBookmark(
        id=f"bm-{uuid.uuid4().hex[:10]}",
        user_id=current_user.id,
        item_id=payload.item_id,
        item_type=payload.item_type,
        title=payload.title,
        subject=payload.subject,
    )
    db.add(bm)
    db.commit()
    return {"success": True, "bookmark": {"id": bm.id, "item_id": bm.item_id}}


@fmge_dashboard_router.delete("/bookmarks/{bookmark_id}")
def delete_bookmark(
    bookmark_id: str,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    bm = (
        db.query(FMGEBookmark)
        .filter(FMGEBookmark.id == bookmark_id, FMGEBookmark.user_id == current_user.id)
        .first()
    )
    if not bm:
        raise HTTPException(status_code=404, detail="Bookmark not found.")
    db.delete(bm)
    db.commit()
    return {"success": True, "deleted": bookmark_id}


@fmge_dashboard_router.get("/notes")
def list_notes(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(FMGENote)
        .filter(FMGENote.user_id == current_user.id)
        .order_by(FMGENote.is_pinned.desc(), FMGENote.updated_at.desc())
        .all()
    )
    return {
        "success": True,
        "notes": [
            {
                "id": n.id,
                "title": n.title,
                "content": n.content,
                "tags": n.tags or [],
                "subject": n.subject,
                "is_pinned": bool(n.is_pinned),
                "updated_at": n.updated_at.isoformat() if n.updated_at else None,
            }
            for n in rows
        ],
    }


@fmge_dashboard_router.post("/notes")
def create_note(
    payload: NoteCreatePayload,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    note = FMGENote(
        id=f"note-{uuid.uuid4().hex[:10]}",
        user_id=current_user.id,
        title=payload.title.strip(),
        content=payload.content.strip(),
        tags=payload.tags,
        subject=payload.subject,
        is_pinned=payload.is_pinned,
    )
    db.add(note)
    db.commit()
    return {
        "success": True,
        "note": {
            "id": note.id,
            "title": note.title,
            "content": note.content,
            "tags": note.tags or [],
            "subject": note.subject,
            "is_pinned": bool(note.is_pinned),
        },
    }


@fmge_dashboard_router.delete("/notes/{note_id}")
def delete_note(
    note_id: str,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    note = (
        db.query(FMGENote)
        .filter(FMGENote.id == note_id, FMGENote.user_id == current_user.id)
        .first()
    )
    if not note:
        raise HTTPException(status_code=404, detail="Note not found.")
    db.delete(note)
    db.commit()
    return {"success": True, "deleted": note_id}


@fmge_dashboard_router.get("/achievements")
def get_dashboard_achievements(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    attempts_count = db.query(FMGEQuestionAttempt).filter(FMGEQuestionAttempt.user_id == current_user.id).count()
    mocks_passed = (
        db.query(FMGEMockSession)
        .filter(
            FMGEMockSession.user_id == current_user.id,
            FMGEMockSession.status == "completed",
            FMGEMockSession.passed == True,
        )
        .count()
    )
    certs = db.query(FMGECertificate).filter(FMGECertificate.user_id == current_user.id).all()
    xp = attempts_count * 10 + mocks_passed * 200
    level = max(1, (xp // 500) + 1)
    return {
        "success": True,
        "xp": xp,
        "level": level,
        "questions_solved": attempts_count,
        "mocks_passed": mocks_passed,
        "certificates": [
            {"id": c.id, "title": c.title, "issue_date": c.issue_date, "status": c.status}
            for c in certs
        ],
    }


@fmge_dashboard_router.get("/subscription")
def get_dashboard_subscription(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    sub = db.query(FMGESubscription).filter(FMGESubscription.user_id == current_user.id).first()
    return {
        "success": True,
        "subscription": {
            "plan_id": sub.plan_id if sub else "free",
            "status": sub.status if sub else "ACTIVE",
            "billing_cycle": sub.billing_cycle if sub else "monthly",
            "wallet_credits_inr": sub.wallet_credits_inr if sub else 0.0,
            "auto_renew": bool(sub.auto_renew) if sub else False,
            "expires_at": sub.expires_at.isoformat() if sub and sub.expires_at else None,
        },
    }
