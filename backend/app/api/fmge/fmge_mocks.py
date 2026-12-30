from datetime import datetime
from typing import Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...database import get_db
from ...models_fmge import (
    FMGEMockSession,
    FMGEMockTemplate,
    FMGEQuestion,
    FMGEQuestionAttempt,
    FMGEUserProfile,
)
from .fmge_auth import get_fmge_current_user

fmge_mocks_router = APIRouter(prefix="/mock-tests", tags=["FMGE AI Mock Test Engine"])


class CreateMockRequest(BaseModel):
    template_id: Optional[str] = None
    title: str = "Custom NBE CBT Practice Mock"
    subjects: List[str] = []
    total_questions: int = 30
    duration_mins: int = 30


class AutoSaveRequest(BaseModel):
    test_id: Optional[str] = None
    session_id: Optional[str] = None
    answers: Dict[str, int] = {}
    time_remaining_seconds: int = 1800


class SubmitMockRequest(BaseModel):
    test_id: Optional[str] = None
    session_id: Optional[str] = None
    answers: Dict[str, int] = {}
    time_taken_seconds: int = 0


def _select_questions_for_mock(db: Session, subjects: List[str], limit: int) -> List[FMGEQuestion]:
    query = db.query(FMGEQuestion)
    if subjects and "all" not in [s.lower() for s in subjects]:
        lowered = [s.lower() for s in subjects]
        matched = [
            q for q in query.all()
            if q.subject_slug.lower() in lowered or q.subject.lower() in lowered
        ]
        if matched:
            return matched[:limit]
    return query.order_by(FMGEQuestion.id.asc()).limit(limit).all()


@fmge_mocks_router.get("/list")
def list_mock_templates(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    templates = db.query(FMGEMockTemplate).all()
    user_sessions = (
        db.query(FMGEMockSession)
        .filter(FMGEMockSession.user_id == current_user.id)
        .order_by(FMGEMockSession.created_at.desc())
        .all()
    )
    available_q_count = db.query(FMGEQuestion).count()

    completed_by_template: Dict[str, List[FMGEMockSession]] = {}
    for s in user_sessions:
        if s.status == "completed" and s.template_id:
            completed_by_template.setdefault(s.template_id, []).append(s)

    return {
        "success": True,
        "mocks": [
            {
                "id": t.id,
                "title": t.title,
                "type": t.type,
                "total_questions": min(t.total_questions, available_q_count) if available_q_count else 0,
                "declared_total_questions": t.total_questions,
                "duration_mins": t.duration_mins,
                "parts": t.parts or [],
                "difficulty": t.difficulty,
                "pass_cutoff": t.pass_cutoff,
                "attempts_count": len(completed_by_template.get(t.id, [])),
                "best_score": max(
                    [s.calculated_score for s in completed_by_template.get(t.id, [])],
                    default=None,
                ),
            }
            for t in templates
        ],
        "recent_sessions": [
            {
                "id": s.id,
                "template_id": s.template_id,
                "title": s.title,
                "status": s.status,
                "calculated_score": s.calculated_score,
                "max_marks": s.max_marks,
                "passed": bool(s.passed),
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in user_sessions[:10]
        ],
    }


@fmge_mocks_router.post("/create")
def create_custom_mock(
    payload: CreateMockRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    questions = _select_questions_for_mock(db, payload.subjects, max(1, payload.total_questions))
    if not questions:
        raise HTTPException(status_code=404, detail="No questions available in database to construct mock test.")

    total_q = len(questions)
    pass_cutoff = max(1, int(round(total_q * 0.5)))
    session_id = f"mock-{uuid.uuid4().hex[:10]}"
    session = FMGEMockSession(
        id=session_id,
        user_id=current_user.id,
        template_id=payload.template_id,
        title=payload.title.strip() or "Custom NBE CBT Practice Mock",
        subjects=payload.subjects,
        total_questions=total_q,
        duration_mins=max(5, payload.duration_mins),
        question_ids=[q.id for q in questions],
        answers={},
        time_remaining_seconds=max(5, payload.duration_mins) * 60,
        status="in_progress",
        max_marks=total_q,
        pass_cutoff=pass_cutoff,
    )
    db.add(session)
    db.commit()

    return {
        "success": True,
        "session_id": session.id,
        "test_id": session.id,
        "title": session.title,
        "total_questions": total_q,
        "duration_mins": session.duration_mins,
        "pass_cutoff": pass_cutoff,
    }


def _get_or_create_session_for_id(
    db: Session,
    id_or_template: str,
    current_user: FMGEUserProfile,
) -> FMGEMockSession:
    session = db.query(FMGEMockSession).filter(FMGEMockSession.id == id_or_template).first()
    if session:
        if session.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="You do not have access to this mock session.")
        return session

    template = db.query(FMGEMockTemplate).filter(FMGEMockTemplate.id == id_or_template).first()
    if not template:
        raise HTTPException(status_code=404, detail="Mock test session or template not found.")

    # Reuse existing in-progress session for this template if available
    existing = (
        db.query(FMGEMockSession)
        .filter(
            FMGEMockSession.user_id == current_user.id,
            FMGEMockSession.template_id == template.id,
            FMGEMockSession.status == "in_progress",
        )
        .order_by(FMGEMockSession.created_at.desc())
        .first()
    )
    if existing:
        return existing

    questions = _select_questions_for_mock(db, [], template.total_questions)
    if not questions:
        raise HTTPException(status_code=404, detail="No questions available in database for mock template.")

    total_q = len(questions)
    pass_cutoff = min(template.pass_cutoff, total_q) if total_q < template.pass_cutoff else template.pass_cutoff
    if total_q < 10:
        pass_cutoff = max(1, int(round(total_q * 0.5)))

    new_sess = FMGEMockSession(
        id=f"mock-{uuid.uuid4().hex[:10]}",
        user_id=current_user.id,
        template_id=template.id,
        title=template.title,
        subjects=[],
        total_questions=total_q,
        duration_mins=template.duration_mins,
        question_ids=[q.id for q in questions],
        answers={},
        time_remaining_seconds=template.duration_mins * 60,
        status="in_progress",
        max_marks=total_q,
        pass_cutoff=pass_cutoff,
    )
    db.add(new_sess)
    db.commit()
    db.refresh(new_sess)
    return new_sess


@fmge_mocks_router.get("/{id}/questions")
def get_mock_questions(
    id: str,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    session = _get_or_create_session_for_id(db, id, current_user)
    q_ids = session.question_ids or []
    questions = db.query(FMGEQuestion).filter(FMGEQuestion.id.in_(q_ids)).all()
    q_map = {q.id: q for q in questions}
    ordered = [q_map[qid] for qid in q_ids if qid in q_map]

    return {
        "success": True,
        "session_id": session.id,
        "test_id": session.id,
        "template_id": session.template_id,
        "title": session.title,
        "status": session.status,
        "time_remaining_seconds": session.time_remaining_seconds,
        "saved_answers": session.answers or {},
        "questions": [
            {
                "id": q.id,
                "subject": q.subject,
                "subject_slug": q.subject_slug,
                "topic": q.topic,
                "difficulty": q.difficulty,
                "marks": q.marks,
                "is_ibq": bool(q.is_ibq),
                "image_url": q.image_url,
                "question_stem": q.question_stem,
                "options": q.options,
            }
            for q in ordered
        ],
    }


def _handle_autosave(
    session_key: str,
    payload: AutoSaveRequest,
    current_user: FMGEUserProfile,
    db: Session,
):
    session = _get_or_create_session_for_id(db, session_key, current_user)
    if session.status == "completed":
        raise HTTPException(status_code=400, detail="Completed mock session cannot be modified.")
    session.answers = payload.answers
    session.time_remaining_seconds = max(0, payload.time_remaining_seconds)
    db.commit()
    return {"success": True, "session_id": session.id, "saved_count": len(payload.answers)}


@fmge_mocks_router.post("/autosave")
def autosave_mock_body(
    payload: AutoSaveRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    target_id = payload.session_id or payload.test_id
    if not target_id:
        raise HTTPException(status_code=400, detail="session_id or test_id is required.")
    return _handle_autosave(target_id, payload, current_user, db)


@fmge_mocks_router.post("/{id}/auto-save")
def autosave_mock_path(
    id: str,
    payload: AutoSaveRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    return _handle_autosave(id, payload, current_user, db)


def _evaluate_and_finalize_mock(
    session_key: str,
    payload: SubmitMockRequest,
    current_user: FMGEUserProfile,
    db: Session,
):
    session = _get_or_create_session_for_id(db, session_key, current_user)
    q_ids = session.question_ids or []
    questions = db.query(FMGEQuestion).filter(FMGEQuestion.id.in_(q_ids)).all()
    q_map = {q.id: q for q in questions}
    ordered = [q_map[qid] for qid in q_ids if qid in q_map]

    submitted_answers = payload.answers if payload.answers else (session.answers or {})
    normalized_answers: Dict[str, int] = {}
    for k, v in submitted_answers.items():
        try:
            normalized_answers[str(int(k))] = int(v)
        except (TypeError, ValueError):
            continue

    correct_count = 0
    incorrect_count = 0
    unattempted_count = 0
    subject_breakdown: Dict[str, Dict[str, float]] = {}
    review_questions = []

    already_completed = session.status == "completed"

    for q in ordered:
        ans = normalized_answers.get(str(q.id))
        bucket = subject_breakdown.setdefault(q.subject, {"correct": 0, "total": 0, "accuracy_pct": 0.0})
        bucket["total"] += 1

        is_correct = ans is not None and ans == q.correct_option
        if ans is None:
            unattempted_count += 1
        elif is_correct:
            correct_count += 1
            bucket["correct"] += 1
        else:
            incorrect_count += 1

        if not already_completed and ans is not None:
            db.add(
                FMGEQuestionAttempt(
                    user_id=current_user.id,
                    question_id=q.id,
                    subject=q.subject,
                    topic=q.topic,
                    selected_option=ans,
                    correct_option=q.correct_option,
                    is_correct=is_correct,
                    time_taken_seconds=max(1, payload.time_taken_seconds // max(len(ordered), 1)),
                    confidence_level="Mock Exam",
                )
            )

        review_questions.append(
            {
                "id": q.id,
                "subject": q.subject,
                "topic": q.topic,
                "question_stem": q.question_stem,
                "options": q.options,
                "selected_option": ans,
                "correct_option": q.correct_option,
                "is_correct": is_correct,
                "explanation": q.explanation,
            }
        )

    for bucket in subject_breakdown.values():
        bucket["accuracy_pct"] = (
            round((bucket["correct"] / bucket["total"]) * 100.0, 1) if bucket["total"] else 0.0
        )

    total_q = len(ordered)
    pass_cutoff = max(1, int(round(total_q * 0.5))) if total_q < 200 else 150
    passed = correct_count >= pass_cutoff

    if not already_completed:
        session.answers = normalized_answers
        session.time_taken_seconds = max(0, payload.time_taken_seconds)
        session.correct_count = correct_count
        session.calculated_score = correct_count
        session.max_marks = total_q
        session.pass_cutoff = pass_cutoff
        session.passed = passed
        session.subject_breakdown = subject_breakdown
        session.status = "completed"
        session.submitted_at = datetime.utcnow()
        db.commit()

    all_completed = (
        db.query(FMGEMockSession)
        .filter(FMGEMockSession.status == "completed", FMGEMockSession.max_marks > 0)
        .all()
    )
    my_ratio = (correct_count / total_q) if total_q else 0.0
    below_or_equal = sum(
        1 for m in all_completed
        if (m.calculated_score / max(m.max_marks, 1)) <= my_ratio
    )
    percentile = round((below_or_equal / len(all_completed)) * 100.0, 1) if all_completed else 100.0

    attempted_total = correct_count + incorrect_count
    speed_per_q = (
        round(max(payload.time_taken_seconds, 0) / max(attempted_total, 1), 1)
        if attempted_total
        else 0.0
    )

    weak_areas = [
        subj for subj, stats in subject_breakdown.items() if stats["accuracy_pct"] < 50.0
    ]

    return {
        "success": True,
        "session_id": session.id,
        "test_id": session.id,
        "title": session.title,
        "total_score": correct_count,
        "max_marks": total_q,
        "pass_cutoff": pass_cutoff,
        "result": "PASS" if passed else "FAIL",
        "passed": passed,
        "percentile": percentile,
        "correct_count": correct_count,
        "incorrect_count": incorrect_count,
        "unattempted_count": unattempted_count,
        "speed_per_question_seconds": speed_per_q,
        "subject_breakdown": subject_breakdown,
        "mistake_categorization": {
            "incorrect_answers": incorrect_count,
            "unattempted_questions": unattempted_count,
            "weak_subjects": weak_areas,
        },
        "review_questions": review_questions,
        "submitted_at": session.submitted_at.isoformat() if session.submitted_at else None,
    }


@fmge_mocks_router.post("/submit")
def submit_mock_body(
    payload: SubmitMockRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    target_id = payload.session_id or payload.test_id
    if not target_id:
        raise HTTPException(status_code=400, detail="session_id or test_id is required.")
    return _evaluate_and_finalize_mock(target_id, payload, current_user, db)


@fmge_mocks_router.post("/{id}/submit")
def submit_mock_path(
    id: str,
    payload: SubmitMockRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    return _evaluate_and_finalize_mock(id, payload, current_user, db)


@fmge_mocks_router.get("/{id}/result")
def get_mock_result(
    id: str,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    session = db.query(FMGEMockSession).filter(FMGEMockSession.id == id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Mock session not found.")
    if session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied to this mock session.")
    if session.status != "completed":
        raise HTTPException(status_code=400, detail="Mock test has not been submitted yet.")

    return _evaluate_and_finalize_mock(
        session.id,
        SubmitMockRequest(
            session_id=session.id,
            answers=session.answers or {},
            time_taken_seconds=session.time_taken_seconds or 0,
        ),
        current_user,
        db,
    )


@fmge_mocks_router.get("/history")
def get_mock_history(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    sessions = (
        db.query(FMGEMockSession)
        .filter(FMGEMockSession.user_id == current_user.id)
        .order_by(FMGEMockSession.created_at.desc())
        .all()
    )
    return {
        "success": True,
        "history": [
            {
                "id": s.id,
                "title": s.title,
                "template_id": s.template_id,
                "status": s.status,
                "score": s.calculated_score,
                "max_marks": s.max_marks,
                "pass_cutoff": s.pass_cutoff,
                "passed": bool(s.passed),
                "accuracy_pct": round((s.calculated_score / max(s.max_marks, 1)) * 100.0, 1),
                "time_taken_seconds": s.time_taken_seconds,
                "created_at": s.created_at.isoformat() if s.created_at else None,
                "submitted_at": s.submitted_at.isoformat() if s.submitted_at else None,
            }
            for s in sessions
        ],
    }


@fmge_mocks_router.get("/leaderboard")
def get_mock_leaderboard(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    completed = (
        db.query(FMGEMockSession)
        .filter(FMGEMockSession.status == "completed", FMGEMockSession.max_marks > 0)
        .order_by(FMGEMockSession.calculated_score.desc(), FMGEMockSession.time_taken_seconds.asc())
        .limit(25)
        .all()
    )
    user_ids = list({s.user_id for s in completed})
    profiles = (
        {p.id: p for p in db.query(FMGEUserProfile).filter(FMGEUserProfile.id.in_(user_ids)).all()}
        if user_ids
        else {}
    )

    entries = []
    for idx, s in enumerate(completed, start=1):
        p = profiles.get(s.user_id)
        entries.append(
            {
                "rank": idx,
                "user_id": s.user_id,
                "student_name": p.full_name if p else "Medical Candidate",
                "medical_college": p.medical_college if p and p.medical_college else "Verified Candidate",
                "country": p.country_of_study if p and p.country_of_study else "Global",
                "score": s.calculated_score,
                "max_marks": s.max_marks,
                "accuracy_pct": round((s.calculated_score / max(s.max_marks, 1)) * 100.0, 1),
                "mock_title": s.title,
            }
        )

    return {"success": True, "leaderboard": entries}
