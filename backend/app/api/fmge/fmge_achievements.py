from datetime import datetime
import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...database import get_db
from ...models_fmge import (
    FMGECertificate,
    FMGEClinicalSession,
    FMGEImageAnnotation,
    FMGEMockSession,
    FMGEQuestionAttempt,
    FMGEUserProfile,
)
from .fmge_auth import get_fmge_current_user

fmge_achievements_router = APIRouter(prefix="/achievements", tags=["FMGE AI Achievements & Certificates"])


def _compute_real_progression(db: Session, user: FMGEUserProfile):
    attempts = db.query(FMGEQuestionAttempt).filter(FMGEQuestionAttempt.user_id == user.id).all()
    completed_mocks = (
        db.query(FMGEMockSession)
        .filter(FMGEMockSession.user_id == user.id, FMGEMockSession.status == "completed")
        .all()
    )
    passed_mocks = [m for m in completed_mocks if m.passed]
    completed_cases = (
        db.query(FMGEClinicalSession)
        .filter(FMGEClinicalSession.user_id == user.id, FMGEClinicalSession.status == "completed")
        .count()
    )
    annotations = (
        db.query(FMGEImageAnnotation)
        .filter(FMGEImageAnnotation.user_id == user.id)
        .count()
    )

    xp = (
        len(attempts) * 10
        + len(completed_mocks) * 150
        + len(passed_mocks) * 200
        + completed_cases * 100
        + annotations * 40
    )
    level = max(1, (xp // 1000) + 1)
    level_names = {
        1: "Medical Intern",
        2: "Clinical Resident",
        3: "Senior House Officer",
        4: "FMGE Specialist",
        5: "NBE Top Performer",
    }
    level_name = level_names.get(min(level, 5), "NBE Distinction Scholar")

    badges = [
        {
            "id": "b-first-mock",
            "name": "First NBE Mock",
            "desc": "Complete your first timed FMGE Mock Test",
            "category": "Mock Tests",
            "unlocked": len(completed_mocks) >= 1,
            "xp": 150,
        },
        {
            "id": "b-qbank-100",
            "name": "100 Questions Solved",
            "desc": "Answer 100 practice MCQs in the QBank",
            "category": "QBank",
            "unlocked": len(attempts) >= 100,
            "xp": 200,
        },
        {
            "id": "b-mock-pass",
            "name": "Cutoff Qualifier",
            "desc": "Pass an NBE Mock Simulation (>= 50% score)",
            "category": "Mock Tests",
            "unlocked": len(passed_mocks) >= 1,
            "xp": 300,
        },
        {
            "id": "b-clinical-case",
            "name": "Virtual Clinician",
            "desc": "Complete 3 AI Virtual Patient encounters",
            "category": "Clinical",
            "unlocked": completed_cases >= 3,
            "xp": 250,
        },
        {
            "id": "b-image-lab",
            "name": "Imaging Diagnostician",
            "desc": "Submit 5 bounding-box image annotations",
            "category": "Image Lab",
            "unlocked": annotations >= 5,
            "xp": 200,
        },
        {
            "id": "b-high-accuracy",
            "name": "90% Mock Accuracy",
            "desc": "Score >= 90% in a completed mock exam",
            "category": "Mock Tests",
            "unlocked": any(
                (m.calculated_score / max(m.max_marks or 1, 1)) >= 0.9 for m in completed_mocks
            ),
            "xp": 500,
        },
    ]

    # Issue verified database certificate once user actually passes a mock test
    if passed_mocks:
        existing_cert = (
            db.query(FMGECertificate)
            .filter(
                FMGECertificate.user_id == user.id,
                FMGECertificate.title == "FMGE CBT Readiness Qualifier Certificate",
            )
            .first()
        )
        if not existing_cert:
            db.add(
                FMGECertificate(
                    id=f"CERT-FMGE-{uuid.uuid4().hex[:8].upper()}",
                    user_id=user.id,
                    title="FMGE CBT Readiness Qualifier Certificate",
                    issuer="FMGE AI Academic Council",
                    student_name=user.full_name,
                    issue_date=datetime.utcnow().strftime("%Y-%m-%d"),
                    status="Verified & Active",
                )
            )
            db.commit()

    return {
        "xp": xp,
        "level": level,
        "level_name": level_name,
        "next_level_xp": level * 1000,
        "badges": badges,
        "stats": {
            "questions_solved": len(attempts),
            "mocks_completed": len(completed_mocks),
            "mocks_passed": len(passed_mocks),
            "clinical_cases_completed": completed_cases,
            "image_annotations": annotations,
        },
    }


@fmge_achievements_router.get("/overview")
def get_achievements_overview(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    data = _compute_real_progression(db, current_user)
    return {
        "success": True,
        **data,
        "unlocked_count": sum(1 for b in data["badges"] if b["unlocked"]),
        "total_badges": len(data["badges"]),
    }


@fmge_achievements_router.get("/certificates")
def list_user_certificates(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    _compute_real_progression(db, current_user)
    certs = (
        db.query(FMGECertificate)
        .filter(FMGECertificate.user_id == current_user.id)
        .order_by(FMGECertificate.created_at.desc())
        .all()
    )
    return {
        "success": True,
        "certificates": [
            {
                "id": c.id,
                "title": c.title,
                "issuer": c.issuer,
                "student_name": c.student_name,
                "issue_date": c.issue_date,
                "status": c.status,
            }
            for c in certs
        ],
    }


@fmge_achievements_router.get("/verify/{id}")
def verify_certificate_public(id: str, db: Session = Depends(get_db)):
    cert = db.query(FMGECertificate).filter(FMGECertificate.id == id).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate ID not found in verified registry.")
    return {
        "success": True,
        "verified": True,
        "certificate": {
            "id": cert.id,
            "title": cert.title,
            "issuer": cert.issuer,
            "student_name": cert.student_name,
            "issue_date": cert.issue_date,
            "status": cert.status,
        },
    }


@fmge_achievements_router.get("/portfolio")
def get_academic_portfolio(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    prog = _compute_real_progression(db, current_user)
    certs = (
        db.query(FMGECertificate)
        .filter(FMGECertificate.user_id == current_user.id)
        .all()
    )
    return {
        "success": True,
        "portfolio": {
            "student_name": current_user.full_name,
            "medical_college": current_user.medical_college or "Not specified",
            "country_of_study": current_user.country_of_study or "Not specified",
            "target_exam": current_user.target_exam,
            "xp": prog["xp"],
            "level": prog["level"],
            "level_name": prog["level_name"],
            "stats": prog["stats"],
            "unlocked_badges": [b for b in prog["badges"] if b["unlocked"]],
            "certificates": [
                {"id": c.id, "title": c.title, "issue_date": c.issue_date, "status": c.status}
                for c in certs
            ],
        },
    }


@fmge_achievements_router.get("/export")
def export_portfolio_data(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    portfolio = get_academic_portfolio(current_user=current_user, db=db)["portfolio"]
    return {
        "success": True,
        "filename": f"fmge_portfolio_{datetime.utcnow().strftime('%Y%m%d')}.json",
        "mime_type": "application/json",
        "serialized_json": json.dumps(portfolio, indent=2),
        "portfolio": portfolio,
    }
