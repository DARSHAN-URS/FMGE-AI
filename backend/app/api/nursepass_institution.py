from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta
import uuid

from ..database import get_db
from .nursepass_auth import require_role
from ..models_nursepass import (
    NursePassUserProfile,
    NursePassInstitution,
    NursePassInstitutionUser,
    NursePassFacultyProfile,
    NursePassBatch,
    NursePassBatchStudent,
    NursePassAssignment,
    NursePassSeatAllocation,
    NursePassMockResultSummary,
)
from ..services.email_service import send_email

router = APIRouter(prefix="/api/v1/nursepass/institution", tags=["NursePass Institution Management"])


class RegisterInstitutionRequest(BaseModel):
    name: str
    code: str
    accreditation: str = "INC & CCNE Accredited"
    total_seats: int = 100
    subscription_tier: str = "Enterprise B2B Plan"


class InviteStudentRequest(BaseModel):
    full_name: Optional[str] = None
    name: Optional[str] = None
    email: Optional[str] = None
    emails: Optional[List[str]] = None
    target_exam: str = "nclex-rn"
    batch_id: Optional[int] = None


class CreateBatchRequest(BaseModel):
    name: str
    target_exam: str = "oet-nursing"
    academic_year: str = "2026-2027"
    capacity: int = 100
    faculty_name: Optional[str] = None


class CreateAssignmentRequest(BaseModel):
    batch_id: int
    title: str
    description: str
    due_days: Optional[int] = None
    due_date: Optional[str] = None
    total_questions: int = 30


def _resolve_institution(db: Session, user_id: str) -> NursePassInstitution:
    inst = db.query(NursePassInstitution).filter(NursePassInstitution.owner_user_id == user_id).first()
    if not inst:
        membership = (
            db.query(NursePassInstitutionUser)
            .filter(NursePassInstitutionUser.user_id == user_id)
            .first()
        )
        if membership:
            inst = (
                db.query(NursePassInstitution)
                .filter(NursePassInstitution.id == membership.institution_id)
                .first()
            )
    if not inst:
        raise HTTPException(
            status_code=404,
            detail="No nursing institution associated with your account. Register or request institutional access.",
        )
    return inst


@router.post("/register")
def register_institution(
    req: RegisterInstitutionRequest,
    current_user: NursePassUserProfile = Depends(require_role(["institution_admin", "platform_admin"])),
    db: Session = Depends(get_db),
):
    """Registers a B2B nursing institution in PostgreSQL."""
    existing = db.query(NursePassInstitution).filter(NursePassInstitution.code == req.code).first()
    if existing:
        raise HTTPException(status_code=409, detail="Institution code already exists")

    inst = NursePassInstitution(
        name=req.name,
        code=req.code,
        accreditation=req.accreditation,
        total_seats=max(1, req.total_seats),
        used_seats=0,
        subscription_tier=req.subscription_tier,
        owner_user_id=current_user.id,
    )
    db.add(inst)
    db.commit()
    db.refresh(inst)

    db.add(NursePassInstitutionUser(institution_id=inst.id, user_id=current_user.id, role="owner"))
    db.commit()
    return {"status": "success", "institution": inst}


@router.get("/overview")
@router.get("/details")
def get_institution_overview(
    current_user: NursePassUserProfile = Depends(require_role(["institution_admin", "faculty", "platform_admin"])),
    db: Session = Depends(get_db),
):
    """Fetches B2B institution profile, real seat counts, batches, and cohort readiness."""
    inst = _resolve_institution(db, current_user.id)
    batches = db.query(NursePassBatch).filter(NursePassBatch.institution_id == inst.id).all()
    faculty = db.query(NursePassFacultyProfile).filter(NursePassFacultyProfile.institution_id == inst.id).all()

    roster = get_student_roster(None, current_user, db)["students"]
    readiness_vals = [s["ai_readiness"] for s in roster if s["ai_readiness"] > 0]
    avg_readiness = round(sum(readiness_vals) / len(readiness_vals), 1) if readiness_vals else 0.0

    assignments = db.query(NursePassAssignment).filter(NursePassAssignment.institution_id == inst.id).all()
    total_assigned = sum(a.total_assigned for a in assignments)
    total_completed = sum(a.completed_students for a in assignments)
    completion_pct = round((total_completed / total_assigned) * 100, 1) if total_assigned > 0 else 0.0

    available = max(0, inst.total_seats - inst.used_seats)
    util_pct = round((inst.used_seats / inst.total_seats) * 100, 1) if inst.total_seats > 0 else 0.0

    metrics = {
        "total_seats": inst.total_seats,
        "used_seats": inst.used_seats,
        "available_seats": available,
        "utilization_pct": util_pct,
        "subscription_tier": inst.subscription_tier,
    }

    return {
        "status": "success",
        "institution": inst,
        "metrics": metrics,
        "recent_students": roster[:10],
        "batches": batches,
        "active_batches_count": len(batches),
        "faculty_members_count": len(faculty),
        "average_ai_readiness": avg_readiness,
        "average_cohort_readiness": avg_readiness,
        "mock_completion_rate": f"{completion_pct}%",
    }


@router.get("/students")
def get_student_roster(
    batch_id: Optional[int] = None,
    current_user: NursePassUserProfile = Depends(require_role(["institution_admin", "faculty", "platform_admin"])),
    db: Session = Depends(get_db),
):
    """Fetches real institutional students from seat allocations, users, and batches."""
    inst = _resolve_institution(db, current_user.id)
    allocations = db.query(NursePassSeatAllocation).filter(NursePassSeatAllocation.institution_id == inst.id).all()

    batches = {b.id: b.name for b in db.query(NursePassBatch).filter(NursePassBatch.institution_id == inst.id).all()}
    students = []

    for alloc in allocations:
        profile = None
        email = ""
        full_name = ""
        if alloc.student_user_id.startswith("invited:"):
            parts = alloc.student_user_id.split(":", 2)
            email = parts[1] if len(parts) > 1 else ""
            full_name = parts[2] if len(parts) > 2 else email
            profile = db.query(NursePassUserProfile).filter(NursePassUserProfile.email == email).first()
        else:
            profile = db.query(NursePassUserProfile).filter(NursePassUserProfile.id == alloc.student_user_id).first()

        uid = profile.id if profile else alloc.student_user_id
        batch_link = db.query(NursePassBatchStudent).filter(NursePassBatchStudent.student_user_id == uid).first()
        if batch_id and (not batch_link or batch_link.batch_id != batch_id):
            continue

        mocks = db.query(NursePassMockResultSummary).filter(NursePassMockResultSummary.user_id == uid).all()
        readiness = round(sum(m.ai_readiness_score for m in mocks) / len(mocks), 1) if mocks else 0.0
        q_count = sum(m.total_questions for m in mocks)

        students.append(
            {
                "user_id": uid,
                "full_name": profile.full_name if profile else (full_name or "Invited Candidate"),
                "email": profile.email if profile else email,
                "target_exam": profile.target_exam if profile else "NCLEX-RN",
                "batch_name": batches.get(batch_link.batch_id, "Unassigned") if batch_link else "Unassigned",
                "ai_readiness": readiness,
                "questions_solved": q_count,
                "seat_status": alloc.status,
                "seat_key": alloc.seat_key,
            }
        )

    return {"status": "success", "students": students, "total_count": len(students)}


@router.post("/students/invite")
def invite_student(
    req: InviteStudentRequest,
    current_user: NursePassUserProfile = Depends(require_role(["institution_admin", "platform_admin"])),
    db: Session = Depends(get_db),
):
    """Allocates real seat license(s) in DB and sends invitation email(s) if configured."""
    inst = _resolve_institution(db, current_user.id)
    email_list = [e.strip() for e in (req.emails or []) if e and e.strip()]
    if req.email and req.email.strip():
        email_list.append(req.email.strip())

    if not email_list:
        raise HTTPException(status_code=400, detail="Student email is required")

    if inst.used_seats + len(email_list) > inst.total_seats:
        raise HTTPException(status_code=400, detail="Institution seat capacity exceeded.")

    candidate_name = (req.full_name or req.name or "").strip()
    issued_keys = []

    for email in email_list:
        user_profile = db.query(NursePassUserProfile).filter(NursePassUserProfile.email == email).first()
        target_uid = user_profile.id if user_profile else f"invited:{email}:{candidate_name or email}"

        seat_key = f"SEAT-{inst.code[:6].upper()}-{uuid.uuid4().hex[:6].upper()}"
        alloc = NursePassSeatAllocation(
            institution_id=inst.id,
            student_user_id=target_uid,
            seat_key=seat_key,
            status="active",
            expires_at=datetime.utcnow() + timedelta(days=365),
        )
        db.add(alloc)
        inst.used_seats += 1
        issued_keys.append(seat_key)

        if req.batch_id:
            batch = (
                db.query(NursePassBatch)
                .filter(
                    NursePassBatch.id == req.batch_id,
                    NursePassBatch.institution_id == inst.id,
                )
                .first()
            )
            if batch:
                db.add(NursePassBatchStudent(batch_id=batch.id, student_user_id=target_uid))
                batch.student_count = (batch.student_count or 0) + 1

        send_email(
            email,
            f"NursePass Institutional Seat Invitation — {inst.name}",
            f"<p>Hello {candidate_name or email},</p>"
            f"<p>You have been allocated seat license <strong>{seat_key}</strong> by {inst.name} "
            f"for {req.target_exam.upper()} preparation.</p>",
        )

    db.commit()
    return {
        "status": "success",
        "message": f"Issued {len(issued_keys)} seat license(s)",
        "seat_key": issued_keys[0],
        "seat_keys": issued_keys,
        "invited_count": len(issued_keys),
        "remaining_seats": max(0, inst.total_seats - inst.used_seats),
    }


@router.get("/faculty")
def get_faculty_roster(
    current_user: NursePassUserProfile = Depends(require_role(["institution_admin", "faculty", "platform_admin"])),
    db: Session = Depends(get_db),
):
    inst = _resolve_institution(db, current_user.id)
    faculty = db.query(NursePassFacultyProfile).filter(NursePassFacultyProfile.institution_id == inst.id).all()
    return {"status": "success", "faculty": faculty}


@router.get("/batches")
def get_institution_batches(
    current_user: NursePassUserProfile = Depends(require_role(["institution_admin", "faculty", "platform_admin"])),
    db: Session = Depends(get_db),
):
    inst = _resolve_institution(db, current_user.id)
    batches = db.query(NursePassBatch).filter(NursePassBatch.institution_id == inst.id).all()
    return {"status": "success", "batches": batches}


@router.post("/batches")
def create_institution_batch(
    req: CreateBatchRequest,
    current_user: NursePassUserProfile = Depends(require_role(["institution_admin", "platform_admin"])),
    db: Session = Depends(get_db),
):
    inst = _resolve_institution(db, current_user.id)
    batch = NursePassBatch(
        institution_id=inst.id,
        name=req.name,
        target_exam=req.target_exam,
        academic_year=req.academic_year,
        capacity=req.capacity,
        student_count=0,
        faculty_name=req.faculty_name or current_user.full_name,
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    return {"status": "success", "batch": batch}


@router.get("/assignments")
def get_institution_assignments(
    batch_id: Optional[int] = None,
    current_user: NursePassUserProfile = Depends(require_role(["institution_admin", "faculty", "platform_admin"])),
    db: Session = Depends(get_db),
):
    inst = _resolve_institution(db, current_user.id)
    query = db.query(NursePassAssignment).filter(NursePassAssignment.institution_id == inst.id)
    if batch_id:
        query = query.filter(NursePassAssignment.batch_id == batch_id)
    assignments = query.all()
    return {"status": "success", "assignments": assignments}


@router.post("/assignments")
def create_institution_assignment(
    req: CreateAssignmentRequest,
    current_user: NursePassUserProfile = Depends(require_role(["institution_admin", "faculty", "platform_admin"])),
    db: Session = Depends(get_db),
):
    inst = _resolve_institution(db, current_user.id)
    batch = (
        db.query(NursePassBatch)
        .filter(
            NursePassBatch.id == req.batch_id,
            NursePassBatch.institution_id == inst.id,
        )
        .first()
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Target batch not found")

    if req.due_date:
        try:
            due_dt = datetime.fromisoformat(req.due_date.replace("Z", "+00:00"))
        except ValueError:
            due_dt = datetime.utcnow() + timedelta(days=req.due_days or 7)
    else:
        due_dt = datetime.utcnow() + timedelta(days=req.due_days or 7)

    assignment = NursePassAssignment(
        institution_id=inst.id,
        batch_id=req.batch_id,
        title=req.title,
        description=req.description,
        due_date=due_dt,
        total_questions=req.total_questions,
        completed_students=0,
        total_assigned=batch.student_count or 0,
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return {"status": "success", "assignment": assignment}


@router.get("/seats")
def get_seat_metrics(
    current_user: NursePassUserProfile = Depends(require_role(["institution_admin", "faculty", "platform_admin"])),
    db: Session = Depends(get_db),
):
    inst = _resolve_institution(db, current_user.id)
    available = max(0, inst.total_seats - inst.used_seats)
    util_pct = round((inst.used_seats / inst.total_seats) * 100, 1) if inst.total_seats > 0 else 0.0
    metrics = {
        "total_seats": inst.total_seats,
        "used_seats": inst.used_seats,
        "available_seats": available,
        "utilization_pct": util_pct,
        "subscription_tier": inst.subscription_tier,
    }
    return {
        "status": "success",
        "metrics": metrics,
        "total_seats": inst.total_seats,
        "used_seats": inst.used_seats,
        "available_seats": available,
        "subscription_tier": inst.subscription_tier,
    }
