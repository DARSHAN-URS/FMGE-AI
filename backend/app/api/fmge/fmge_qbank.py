from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...database import get_db
from ...models_fmge import (
    FMGEBookmark,
    FMGEQuestion,
    FMGEQuestionAttempt,
    FMGEQuestionReport,
    FMGESubject,
    FMGEUserProfile,
)
from .fmge_auth import get_fmge_current_user

fmge_qbank_router = APIRouter(prefix="/questions", tags=["FMGE AI Question Bank"])


class AttemptRequest(BaseModel):
    question_id: int
    selected_option: int
    time_taken_seconds: int = 0
    confidence_level: str = "Medium"


class BookmarkRequest(BaseModel):
    question_id: int


class ReportRequest(BaseModel):
    question_id: int
    issue_type: str
    details: str


@fmge_qbank_router.get("/taxonomy")
def get_qbank_taxonomy(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    subjects = db.query(FMGESubject).order_by(FMGESubject.weightage_qs.desc()).all()
    user_attempts = (
        db.query(FMGEQuestionAttempt)
        .filter(FMGEQuestionAttempt.user_id == current_user.id)
        .all()
    )

    by_subject = {}
    for att in user_attempts:
        bucket = by_subject.setdefault(att.subject, {"attempted": 0, "correct": 0})
        bucket["attempted"] += 1
        if att.is_correct:
            bucket["correct"] += 1

    taxonomy = []
    for sub in subjects:
        live_qs = db.query(FMGEQuestion).filter(FMGEQuestion.subject_slug == sub.id).count()
        stats = by_subject.get(sub.name, {"attempted": 0, "correct": 0})
        acc = (
            round((stats["correct"] / stats["attempted"]) * 100.0, 1)
            if stats["attempted"] > 0
            else 0.0
        )
        taxonomy.append(
            {
                "id": sub.id,
                "slug": sub.id,
                "name": sub.name,
                "category": sub.category,
                "weightage_qs": sub.weightage_qs,
                "total_qs": live_qs if live_qs > 0 else sub.total_qs,
                "live_question_count": live_qs,
                "attempted_qs": stats["attempted"],
                "accuracy_pct": acc,
                "high_yield_topics": sub.high_yield_topics or [],
            }
        )

    return {"success": True, "subjects": taxonomy}


@fmge_qbank_router.get("/list")
def list_questions(
    subject: Optional[str] = None,
    subject_slug: Optional[str] = None,
    topic: Optional[str] = None,
    difficulty: Optional[str] = None,
    is_ibq: Optional[bool] = None,
    bookmarked_only: Optional[bool] = False,
    limit: int = 50,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(FMGEQuestion)
    slug_filter = subject_slug or (subject.lower() if subject else None)
    if slug_filter and slug_filter != "all":
        query = query.filter(
            (FMGEQuestion.subject_slug == slug_filter) | (FMGEQuestion.subject.ilike(f"%{subject or slug_filter}%"))
        )
    if topic:
        query = query.filter(FMGEQuestion.topic.ilike(f"%{topic}%"))
    if difficulty and difficulty.lower() != "all":
        query = query.filter(FMGEQuestion.difficulty == difficulty)
    if is_ibq is not None:
        query = query.filter(FMGEQuestion.is_ibq == is_ibq)

    bookmarked_ids = {
        str(b.item_id)
        for b in db.query(FMGEBookmark)
        .filter(FMGEBookmark.user_id == current_user.id, FMGEBookmark.item_type == "question")
        .all()
    }
    questions = query.order_by(FMGEQuestion.id.asc()).limit(max(1, min(limit, 100))).all()
    if bookmarked_only:
        questions = [q for q in questions if str(q.id) in bookmarked_ids]

    return {
        "success": True,
        "questions": [
            {
                "id": q.id,
                "subject": q.subject,
                "subject_slug": q.subject_slug,
                "topic": q.topic,
                "difficulty": q.difficulty,
                "estimated_time_seconds": q.estimated_time_seconds,
                "marks": q.marks,
                "is_ibq": bool(q.is_ibq),
                "image_url": q.image_url,
                "question_stem": q.question_stem,
                "options": q.options,
                "correct_option": q.correct_option,
                "explanation": q.explanation,
                "is_bookmarked": str(q.id) in bookmarked_ids,
            }
            for q in questions
        ],
        "total": len(questions),
    }


@fmge_qbank_router.post("/attempt")
def record_question_attempt(
    payload: AttemptRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    question = db.query(FMGEQuestion).filter(FMGEQuestion.id == payload.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found.")

    is_correct = payload.selected_option == question.correct_option
    attempt = FMGEQuestionAttempt(
        user_id=current_user.id,
        question_id=question.id,
        subject=question.subject,
        topic=question.topic,
        selected_option=payload.selected_option,
        correct_option=question.correct_option,
        is_correct=is_correct,
        time_taken_seconds=max(0, payload.time_taken_seconds),
        confidence_level=payload.confidence_level,
    )
    db.add(attempt)
    db.commit()

    sub_attempts = (
        db.query(FMGEQuestionAttempt)
        .filter(
            FMGEQuestionAttempt.user_id == current_user.id,
            FMGEQuestionAttempt.subject == question.subject,
        )
        .all()
    )
    sub_correct = sum(1 for a in sub_attempts if a.is_correct)
    subject_acc = round((sub_correct / len(sub_attempts)) * 100.0, 1) if sub_attempts else 0.0

    return {
        "success": True,
        "question_id": question.id,
        "selected_option": payload.selected_option,
        "correct_option": question.correct_option,
        "is_correct": is_correct,
        "explanation": question.explanation,
        "subject": question.subject,
        "subject_accuracy_pct": subject_acc,
    }


@fmge_qbank_router.get("/rapid-revision")
def get_rapid_revision_pearls(
    subject: Optional[str] = None,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(FMGEQuestion)
    if subject and subject.lower() != "all":
        query = query.filter(
            (FMGEQuestion.subject_slug == subject.lower()) | (FMGEQuestion.subject.ilike(f"%{subject}%"))
        )
    questions = query.order_by(FMGEQuestion.id.asc()).limit(30).all()
    pearls = []
    for q in questions:
        exp = q.explanation if isinstance(q.explanation, dict) else {}
        pearls.append(
            {
                "id": f"pearl-{q.id}",
                "question_id": q.id,
                "subject": q.subject,
                "topic": q.topic,
                "pearl": exp.get("high_yield_pearl") or exp.get("summary") or q.question_stem[:160],
                "summary": exp.get("summary") or "",
                "reference": exp.get("reference") or "NBE FMGE High-Yield Curriculum",
            }
        )
    return {"success": True, "pearls": pearls}


@fmge_qbank_router.post("/bookmark")
def toggle_question_bookmark(
    payload: BookmarkRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(FMGEBookmark)
        .filter(
            FMGEBookmark.user_id == current_user.id,
            FMGEBookmark.item_type == "question",
            FMGEBookmark.item_id == str(payload.question_id),
        )
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()
        return {"success": True, "is_bookmarked": False}

    question = db.query(FMGEQuestion).filter(FMGEQuestion.id == payload.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found.")

    db.add(
        FMGEBookmark(
            id=f"bm-{uuid.uuid4().hex[:10]}",
            user_id=current_user.id,
            item_id=str(question.id),
            item_type="question",
            title=question.question_stem[:160],
            subject=question.subject,
        )
    )
    db.commit()
    return {"success": True, "is_bookmarked": True}


@fmge_qbank_router.post("/report")
def report_question_issue(
    payload: ReportRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    question = db.query(FMGEQuestion).filter(FMGEQuestion.id == payload.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found.")
    rep = FMGEQuestionReport(
        user_id=current_user.id,
        question_id=question.id,
        issue_type=payload.issue_type.strip(),
        details=payload.details.strip(),
    )
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return {
        "success": True,
        "report_id": rep.id,
        "message": "Question error report submitted to the academic editorial queue.",
    }
