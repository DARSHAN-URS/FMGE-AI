from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
import uuid

from ..database import get_db
from .nursepass_auth import get_current_user
from ..models_nursepass import (
    NursePassUserProfile,
    NursePassCertificate,
    NursePassBadge,
    NursePassMockResultSummary,
    NursePassStudySession,
)

router = APIRouter(prefix="/api/v1/nursepass/certificates", tags=["NursePass Digital Certificates & Verification"])


class GenerateCertRequest(BaseModel):
    cert_type: str
    title: str
    description: str


@router.get("")
def get_user_certificates(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches real digital certificates earned by the user."""
    certs = (
        db.query(NursePassCertificate)
        .filter(NursePassCertificate.user_id == current_user.id)
        .order_by(NursePassCertificate.issue_date.desc())
        .all()
    )
    return {"status": "success", "certificates": certs}


@router.post("/generate")
def generate_certificate(
    req: GenerateCertRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generates a new verifiable digital certificate persisted in DB."""
    cert_uuid = f"CERT-NP-{uuid.uuid4().hex[:8].upper()}"
    new_cert = NursePassCertificate(
        cert_uuid=cert_uuid,
        user_id=current_user.id,
        cert_type=req.cert_type,
        title=req.title,
        description=req.description,
        recipient_name=current_user.full_name or "Registered Nurse Candidate",
        issuing_authority="NursePass Nursing Examination Board",
        qr_verification_url=f"/certificates/verify/{cert_uuid}",
        is_valid=True,
    )
    db.add(new_cert)
    db.commit()
    db.refresh(new_cert)

    return {"status": "success", "certificate": new_cert}


@router.get("/verify/{cert_uuid}")
def verify_certificate_public(cert_uuid: str, db: Session = Depends(get_db)):
    """Public verification endpoint checking real DB certificate records."""
    cert = db.query(NursePassCertificate).filter(NursePassCertificate.cert_uuid == cert_uuid).first()
    if not cert:
        return {
            "status": "invalid",
            "message": "Certificate identifier not found or revoked.",
            "is_valid": False,
        }

    return {
        "status": "success",
        "is_valid": cert.is_valid,
        "certificate": {
            "cert_uuid": cert.cert_uuid,
            "title": cert.title,
            "description": cert.description,
            "recipient_name": cert.recipient_name,
            "issuing_authority": cert.issuing_authority,
            "issue_date": cert.issue_date.strftime("%B %d, %Y"),
            "qr_verification_url": cert.qr_verification_url,
        },
    }


@router.get("/achievements")
def get_user_achievements(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Computes genuine XP points, level, milestones, and unlocked badges from DB records."""
    mocks = db.query(NursePassMockResultSummary).filter(NursePassMockResultSummary.user_id == current_user.id).all()
    sessions = db.query(NursePassStudySession).filter(NursePassStudySession.user_id == current_user.id).all()
    badges = db.query(NursePassBadge).filter(NursePassBadge.user_id == current_user.id).all()

    total_q = sum(s.questions_attempted for s in sessions) + sum(m.total_questions for m in mocks)
    total_hours = round((sum(s.duration_mins for s in sessions) + sum(m.time_taken_mins for m in mocks)) / 60.0, 1)
    total_xp = (total_q * 5) + (len(mocks) * 50) + (len(badges) * 100)
    level = max(1, (total_xp // 500) + 1)

    achievement = {
        "user_id": current_user.id,
        "total_xp": total_xp,
        "user_level": level,
        "user_title": f"Level {level} Nurse Practitioner",
        "questions_milestone": total_q,
        "hours_milestone": total_hours,
        "mock_milestone": len(mocks),
        "streak_days": 0,
    }
    return {"status": "success", "achievement": achievement, "badges": badges}
