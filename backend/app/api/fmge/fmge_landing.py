from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from ...database import get_db
from ...models_fmge import (
    FMGEBlogPost,
    FMGEContactLead,
    FMGEMockSession,
    FMGEPricingPlan,
    FMGEQuestion,
    FMGEQuestionAttempt,
    FMGESubject,
    FMGETestimonial,
    FMGETutorConversation,
    FMGEUserProfile,
)
from ...services.email_service import send_email

fmge_landing_router = APIRouter(tags=["FMGE AI Landing"])


class ContactFormRequest(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    target_exam_year: Optional[str] = None
    medical_college: Optional[str] = None
    country_of_study: Optional[str] = None
    message: str


class ContactFormResponse(BaseModel):
    success: bool
    ticket_id: str
    message: str


@fmge_landing_router.get("/stats")
def get_platform_stats(db: Session = Depends(get_db)):
    """Return real database counts across FMGE AI tables."""
    students_enrolled = db.query(FMGEUserProfile).count()
    questions_solved = db.query(FMGEQuestionAttempt).count()
    ai_tutor_sessions = db.query(FMGETutorConversation).count()
    completed_mocks = (
        db.query(FMGEMockSession)
        .filter(FMGEMockSession.status == "completed")
        .all()
    )
    mock_tests_completed = len(completed_mocks)
    passed_mocks = sum(1 for m in completed_mocks if m.passed)
    pass_rate = (
        f"{round((passed_mocks / mock_tests_completed) * 100.0, 1)}%"
        if mock_tests_completed > 0
        else "N/A"
    )

    return {
        "success": True,
        "metrics": {
            "students_enrolled": students_enrolled,
            "questions_solved": questions_solved,
            "questions_in_bank": db.query(FMGEQuestion).count(),
            "ai_tutor_sessions": ai_tutor_sessions,
            "mock_tests_completed": mock_tests_completed,
            "subjects_covered": db.query(FMGESubject).count(),
            "fmge_pass_rate": pass_rate,
        },
    }


@fmge_landing_router.get("/subjects")
def get_fmge_subjects(category: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(FMGESubject)
    if category and category.lower() != "all":
        query = query.filter(FMGESubject.category == category)
    subjects = query.order_by(FMGESubject.weightage_qs.desc(), FMGESubject.name.asc()).all()

    result = []
    for sub in subjects:
        live_count = db.query(FMGEQuestion).filter(FMGEQuestion.subject_slug == sub.id).count()
        result.append(
            {
                "id": sub.id,
                "name": sub.name,
                "category": sub.category,
                "weightage_qs": sub.weightage_qs,
                "total_qs": live_count if live_count > 0 else sub.total_qs,
                "live_question_count": live_count,
                "high_yield_topics": sub.high_yield_topics or [],
                "icon": sub.icon,
            }
        )

    return {"success": True, "subjects": result, "total": len(result)}


@fmge_landing_router.get("/features")
def get_ai_features():
    """Return accurate platform capabilities (static capability catalog, no fabricated metrics)."""
    return {
        "success": True,
        "features": [
            {
                "id": "nbe-cbt-engine",
                "title": "300-Q NBE CBT Mock Simulator",
                "description": "Timed computer-based test engine with automated NBE grading, negative-free scoring, and subject breakdowns.",
                "route": "/mocks",
            },
            {
                "id": "ai-medical-tutor",
                "title": "AI Medical Professor & Doubt Solver",
                "description": "Contextual clinical reasoning across all 19 MBBS subjects, backed by real LLM synthesis.",
                "route": "/ai-tutor",
            },
            {
                "id": "clinical-case-simulator",
                "title": "AI Virtual Patient & Ward Simulator",
                "description": "Interactive patient history taking, examination, investigations, and treatment evaluation.",
                "route": "/clinical-cases",
            },
            {
                "id": "medical-image-lab",
                "title": "Educational PACS Image Lab",
                "description": "Practice bounding-box localization on X-rays, ECGs, CT scans, and pathology slides.",
                "route": "/images",
            },
            {
                "id": "adaptive-study-planner",
                "title": "Adaptive AI Revision Planner",
                "description": "Daily task prioritization tuned to weak subjects and target exam dates.",
                "route": "/planner",
            },
            {
                "id": "analytics-pass-predictor",
                "title": "Pass Probability & Score Analytics",
                "description": "Live subject accuracy matrices and readiness calculations from actual attempts.",
                "route": "/analytics",
            },
        ],
    }


@fmge_landing_router.get("/pricing")
def get_fmge_pricing(db: Session = Depends(get_db)):
    plans = db.query(FMGEPricingPlan).order_by(FMGEPricingPlan.price_inr.asc()).all()
    return {
        "success": True,
        "plans": [
            {
                "id": p.plan_id,
                "plan_id": p.plan_id,
                "name": p.name,
                "price_inr": p.price_inr,
                "billing_cycle": p.billing_cycle,
                "badge": p.badge,
                "features": p.features or [],
                "limitations": p.limitations or [],
                "recommended": bool(p.recommended),
                "cta": p.cta,
            }
            for p in plans
        ],
    }


@fmge_landing_router.get("/testimonials")
def get_fmge_testimonials(db: Session = Depends(get_db)):
    items = db.query(FMGETestimonial).all()
    return {
        "success": True,
        "testimonials": [
            {
                "id": t.id,
                "name": t.name,
                "college": t.college,
                "score_before": t.score_before,
                "score_after": t.score_after,
                "fmge_attempt": t.fmge_attempt,
                "quote": t.quote,
                "avatar": t.avatar,
                "video_url": t.video_url,
            }
            for t in items
        ],
    }


@fmge_landing_router.get("/blog")
def get_fmge_blog_posts(category: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(FMGEBlogPost)
    if category and category.lower() != "all":
        query = query.filter(FMGEBlogPost.category == category)
    posts = query.order_by(FMGEBlogPost.published_at.desc()).all()
    return {
        "success": True,
        "posts": [
            {
                "slug": p.slug,
                "title": p.title,
                "category": p.category,
                "author": p.author,
                "published_at": p.published_at,
                "read_time": p.read_time,
                "summary": p.summary,
                "image": p.image,
            }
            for p in posts
        ],
    }


@fmge_landing_router.get("/blog/{slug}")
def get_fmge_blog_detail(slug: str, db: Session = Depends(get_db)):
    post = db.query(FMGEBlogPost).filter(FMGEBlogPost.slug == slug).first()
    if not post:
        raise HTTPException(status_code=404, detail="Article not found.")
    return {
        "success": True,
        "post": {
            "slug": post.slug,
            "title": post.title,
            "category": post.category,
            "author": post.author,
            "published_at": post.published_at,
            "read_time": post.read_time,
            "summary": post.summary,
            "content": post.content,
            "image": post.image,
        },
    }


@fmge_landing_router.post("/contact", response_model=ContactFormResponse)
def submit_contact_lead(payload: ContactFormRequest, db: Session = Depends(get_db)):
    ticket_id = f"FMGE-{uuid.uuid4().hex[:8].upper()}"
    lead = FMGEContactLead(
        ticket_id=ticket_id,
        name=payload.name.strip(),
        email=payload.email,
        phone=payload.phone,
        target_exam_year=payload.target_exam_year,
        medical_college=payload.medical_college,
        country_of_study=payload.country_of_study,
        message=payload.message.strip(),
    )
    db.add(lead)
    db.commit()

    try:
        send_email(
            to_email=payload.email,
            subject=f"FMGE AI Support Ticket Received ({ticket_id})",
            body_html=(
                f"<p>Hi {payload.name},</p>"
                f"<p>We received your inquiry (Ticket <strong>{ticket_id}</strong>). "
                "Our academic counselors will respond shortly.</p>"
            ),
        )
    except Exception:
        # Inquiry is safely stored in DB even if outbound SMTP is unconfigured
        pass

    return ContactFormResponse(
        success=True,
        ticket_id=ticket_id,
        message="Your inquiry has been logged. Our FMGE academic team will reach out shortly.",
    )
