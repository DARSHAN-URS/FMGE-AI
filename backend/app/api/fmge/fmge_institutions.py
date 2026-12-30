from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...database import get_db
from ...models_fmge import (
    FMGEAssignment,
    FMGEBatch,
    FMGEFacultyMember,
    FMGEInstitution,
    FMGEInstitutionStudent,
    FMGEMockSession,
    FMGEQuestionAttempt,
    FMGEUserProfile,
)
from ...services.email_service import send_email
from .fmge_auth import get_fmge_current_user, require_fmge_role

fmge_institutions_router = APIRouter(prefix="/institutions", tags=["FMGE AI Institution & Faculty Portal"])


class RegisterInstitutionPayload(BaseModel):
    name: str
    country: str
    departments: List[str] = ["General Medicine", "General Surgery", "Pharmacology", "Community Medicine"]
    total_seats: int = 150


class CreateBatchPayload(BaseModel):
    name: str
    department: str
    start_date: str
    end_date: str
    max_students: int = 150
    faculty_lead: Optional[str] = None


class CreateAssignmentPayload(BaseModel):
    batch_id: str
    title: str
    assignment_type: str = "Mock Test"
    due_date: str
    instructions: str


class BulkStudentRow(BaseModel):
    student_name: str
    email: str


class BulkImportPayload(BaseModel):
    batch_id: str
    csv_text: Optional[str] = None
    students: Optional[List[BulkStudentRow]] = None


def _get_owned_institution(db: Session, current_user: FMGEUserProfile) -> FMGEInstitution:
    inst = (
        db.query(FMGEInstitution)
        .filter(FMGEInstitution.owner_user_id == current_user.id)
        .first()
    )
    if not inst and current_user.role == "platform_admin":
        inst = db.query(FMGEInstitution).first()
    if not inst:
        raise HTTPException(
            status_code=404,
            detail="No medical institution registered for this account yet.",
        )
    return inst


@fmge_institutions_router.post("/register")
def register_institution(
    payload: RegisterInstitutionPayload,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(FMGEInstitution)
        .filter(FMGEInstitution.owner_user_id == current_user.id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="An institution is already registered to your account.")

    inst = FMGEInstitution(
        id=f"inst-{uuid.uuid4().hex[:8]}",
        name=payload.name.strip(),
        country=payload.country.strip(),
        owner_user_id=current_user.id,
        departments=payload.departments,
        total_seats=max(1, payload.total_seats),
        used_seats=0,
    )
    db.add(inst)
    if current_user.role not in {"platform_admin", "institution_admin"}:
        current_user.role = "institution_admin"
    db.commit()
    db.refresh(inst)
    return {
        "success": True,
        "institution": {
            "id": inst.id,
            "name": inst.name,
            "country": inst.country,
            "total_seats": inst.total_seats,
            "used_seats": inst.used_seats,
        },
    }


@fmge_institutions_router.get("/overview")
def get_institution_overview(
    current_user: FMGEUserProfile = Depends(require_fmge_role(["institution_admin", "faculty", "platform_admin"])),
    db: Session = Depends(get_db),
):
    inst = _get_owned_institution(db, current_user)
    batches = db.query(FMGEBatch).filter(FMGEBatch.institution_id == inst.id).all()
    students = db.query(FMGEInstitutionStudent).filter(FMGEInstitutionStudent.institution_id == inst.id).all()
    faculty = db.query(FMGEFacultyMember).filter(FMGEFacultyMember.institution_id == inst.id).all()

    student_ids = [s.user_id for s in students if s.user_id]
    mocks = (
        db.query(FMGEMockSession)
        .filter(FMGEMockSession.user_id.in_(student_ids), FMGEMockSession.status == "completed")
        .all()
        if student_ids
        else []
    )
    passed = sum(1 for m in mocks if m.passed)
    pass_rate = f"{round((passed / len(mocks)) * 100.0, 1)}%" if mocks else "N/A"
    at_risk_count = sum(1 for m in mocks if not m.passed)

    return {
        "success": True,
        "institution": {
            "id": inst.id,
            "name": inst.name,
            "country": inst.country,
            "departments": inst.departments or [],
            "total_seats": inst.total_seats,
            "used_seats": len(students),
        },
        "metrics": {
            "enrolled_students": len(students),
            "active_batches": len(batches),
            "faculty_count": len(faculty),
            "at_risk_students": at_risk_count,
            "projected_pass_rate": pass_rate,
        },
    }


@fmge_institutions_router.get("/batches")
def list_batches(
    current_user: FMGEUserProfile = Depends(require_fmge_role(["institution_admin", "faculty", "platform_admin"])),
    db: Session = Depends(get_db),
):
    inst = _get_owned_institution(db, current_user)
    batches = (
        db.query(FMGEBatch)
        .filter(FMGEBatch.institution_id == inst.id)
        .order_by(FMGEBatch.created_at.desc())
        .all()
    )
    return {
        "success": True,
        "batches": [
            {
                "id": b.id,
                "name": b.name,
                "enrollment_code": b.enrollment_code,
                "department": b.department,
                "start_date": b.start_date,
                "end_date": b.end_date,
                "max_students": b.max_students,
                "enrolled_count": db.query(FMGEInstitutionStudent)
                .filter(FMGEInstitutionStudent.batch_id == b.id)
                .count(),
                "faculty_lead": b.faculty_lead,
                "status": b.status,
            }
            for b in batches
        ],
    }


@fmge_institutions_router.post("/create-batch")
def create_batch(
    payload: CreateBatchPayload,
    current_user: FMGEUserProfile = Depends(require_fmge_role(["institution_admin", "platform_admin"])),
    db: Session = Depends(get_db),
):
    inst = _get_owned_institution(db, current_user)
    batch = FMGEBatch(
        id=f"batch-{uuid.uuid4().hex[:8]}",
        institution_id=inst.id,
        name=payload.name.strip(),
        enrollment_code=f"FMGE-{uuid.uuid4().hex[:6].upper()}",
        department=payload.department.strip(),
        start_date=payload.start_date,
        end_date=payload.end_date,
        max_students=max(1, payload.max_students),
        faculty_lead=payload.faculty_lead,
        status="Active",
    )
    db.add(batch)
    db.commit()
    return {
        "success": True,
        "batch": {
            "id": batch.id,
            "name": batch.name,
            "enrollment_code": batch.enrollment_code,
            "department": batch.department,
        },
    }


@fmge_institutions_router.get("/faculty")
def list_faculty(
    current_user: FMGEUserProfile = Depends(require_fmge_role(["institution_admin", "faculty", "platform_admin"])),
    db: Session = Depends(get_db),
):
    inst = _get_owned_institution(db, current_user)
    members = db.query(FMGEFacultyMember).filter(FMGEFacultyMember.institution_id == inst.id).all()
    return {
        "success": True,
        "faculty": [
            {
                "id": f.id,
                "name": f.name,
                "designation": f.designation,
                "department": f.department,
                "user_id": f.user_id,
            }
            for f in members
        ],
    }


@fmge_institutions_router.get("/assignments")
def list_assignments(
    current_user: FMGEUserProfile = Depends(require_fmge_role(["institution_admin", "faculty", "platform_admin"])),
    db: Session = Depends(get_db),
):
    inst = _get_owned_institution(db, current_user)
    items = (
        db.query(FMGEAssignment)
        .filter(FMGEAssignment.institution_id == inst.id)
        .order_by(FMGEAssignment.created_at.desc())
        .all()
    )
    return {
        "success": True,
        "assignments": [
            {
                "id": a.id,
                "batch_id": a.batch_id,
                "title": a.title,
                "assignment_type": a.assignment_type,
                "due_date": a.due_date,
                "instructions": a.instructions,
                "status": a.status,
            }
            for a in items
        ],
    }


@fmge_institutions_router.post("/assignments")
def create_assignment(
    payload: CreateAssignmentPayload,
    current_user: FMGEUserProfile = Depends(require_fmge_role(["institution_admin", "faculty", "platform_admin"])),
    db: Session = Depends(get_db),
):
    inst = _get_owned_institution(db, current_user)
    batch = (
        db.query(FMGEBatch)
        .filter(FMGEBatch.id == payload.batch_id, FMGEBatch.institution_id == inst.id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Target batch not found in your institution.")

    item = FMGEAssignment(
        id=f"asg-{uuid.uuid4().hex[:8]}",
        institution_id=inst.id,
        batch_id=batch.id,
        title=payload.title.strip(),
        assignment_type=payload.assignment_type,
        due_date=payload.due_date,
        instructions=payload.instructions.strip(),
        status="Published to Batch",
    )
    db.add(item)
    db.commit()
    return {
        "success": True,
        "assignment": {
            "id": item.id,
            "title": item.title,
            "batch_id": item.batch_id,
            "status": item.status,
        },
    }


@fmge_institutions_router.get("/risk-profiles")
def get_student_risk_profiles(
    current_user: FMGEUserProfile = Depends(require_fmge_role(["institution_admin", "faculty", "platform_admin"])),
    db: Session = Depends(get_db),
):
    inst = _get_owned_institution(db, current_user)
    students = db.query(FMGEInstitutionStudent).filter(FMGEInstitutionStudent.institution_id == inst.id).all()

    profiles = []
    for st in students:
        latest_mock = None
        acc_pct = 0.0
        if st.user_id:
            latest_mock = (
                db.query(FMGEMockSession)
                .filter(FMGEMockSession.user_id == st.user_id, FMGEMockSession.status == "completed")
                .order_by(FMGEMockSession.submitted_at.desc())
                .first()
            )
            atts = db.query(FMGEQuestionAttempt).filter(FMGEQuestionAttempt.user_id == st.user_id).all()
            if atts:
                acc_pct = round((sum(1 for a in atts if a.is_correct) / len(atts)) * 100.0, 1)

        projected_300 = (
            round((latest_mock.calculated_score / max(latest_mock.max_marks or 1, 1)) * 300)
            if latest_mock
            else round((acc_pct / 100.0) * 300)
        )
        risk = "On Track" if projected_300 >= 150 else ("Moderate Risk" if projected_300 >= 120 else "High Risk")
        profiles.append(
            {
                "id": st.id,
                "student_name": st.student_name,
                "email": st.email,
                "batch_id": st.batch_id,
                "projected_score_300": projected_300,
                "qbank_accuracy_pct": acc_pct,
                "risk_level": risk,
            }
        )

    return {"success": True, "students": profiles}


@fmge_institutions_router.post("/bulk-import")
def bulk_import_students(
    payload: BulkImportPayload,
    current_user: FMGEUserProfile = Depends(require_fmge_role(["institution_admin", "platform_admin"])),
    db: Session = Depends(get_db),
):
    inst = _get_owned_institution(db, current_user)
    batch = (
        db.query(FMGEBatch)
        .filter(FMGEBatch.id == payload.batch_id, FMGEBatch.institution_id == inst.id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found in your institution.")

    rows: List[BulkStudentRow] = list(payload.students or [])
    if payload.csv_text:
        for line in payload.csv_text.splitlines():
            line = line.strip()
            if not line or line.lower().startswith("name,"):
                continue
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 2 and "@" in parts[1]:
                rows.append(BulkStudentRow(student_name=parts[0], email=parts[1]))

    if not rows:
        raise HTTPException(status_code=400, detail="No valid student rows (name,email) provided.")

    if inst.used_seats + len(rows) > inst.total_seats:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient institution seats: {inst.total_seats - inst.used_seats} remaining.",
        )

    imported = 0
    for row in rows:
        existing_profile = (
            db.query(FMGEUserProfile).filter(FMGEUserProfile.email == row.email).first()
        )
        db.add(
            FMGEInstitutionStudent(
                id=f"st-{uuid.uuid4().hex[:8]}",
                institution_id=inst.id,
                batch_id=batch.id,
                user_id=existing_profile.id if existing_profile else None,
                student_name=row.student_name,
                email=row.email,
                status="Invited" if not existing_profile else "Active",
            )
        )
        imported += 1
        try:
            send_email(
                to_email=row.email,
                subject=f"FMGE AI Cohort Invite — {inst.name}",
                body_html=(
                    f"<p>Hello {row.student_name},</p>"
                    f"<p>You have been invited to batch <strong>{batch.name}</strong> at {inst.name}. "
                    f"Enrollment Code: <strong>{batch.enrollment_code}</strong>.</p>"
                ),
            )
        except Exception:
            pass

    inst.used_seats += imported
    db.commit()
    return {
        "success": True,
        "imported_count": imported,
        "batch_id": batch.id,
        "used_seats": inst.used_seats,
        "total_seats": inst.total_seats,
    }
