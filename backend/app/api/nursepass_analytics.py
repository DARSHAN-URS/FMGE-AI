from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime

from ..database import get_db
from .nursepass_auth import get_current_user
from ..models_nursepass import (
    NursePassUserProfile,
    NursePassMockResultSummary,
    NursePassStudySession,
    NursePassQuestionAttempt,
    NursePassStudyPlan,
)

router = APIRouter(prefix="/api/v1/nursepass/analytics", tags=["NursePass Performance Analytics"])


class ExportReportRequest(BaseModel):
    format: str = "pdf"
    include_subjects: bool = True
    include_topics: bool = True


def _build_analytics_data(db: Session, current_user: NursePassUserProfile):
    mocks = (
        db.query(NursePassMockResultSummary)
        .filter(NursePassMockResultSummary.user_id == current_user.id)
        .order_by(NursePassMockResultSummary.created_at.desc())
        .all()
    )
    sessions = db.query(NursePassStudySession).filter(NursePassStudySession.user_id == current_user.id).all()
    attempts = db.query(NursePassQuestionAttempt).filter(NursePassQuestionAttempt.user_id == current_user.id).all()
    plan = db.query(NursePassStudyPlan).filter(NursePassStudyPlan.user_id == current_user.id).first()

    q_total = max(
        len(attempts),
        sum(s.questions_attempted for s in sessions) + sum(m.total_questions for m in mocks),
    )
    q_correct = max(
        sum(1 for a in attempts if a.is_correct),
        sum(s.questions_correct for s in sessions) + sum(m.correct_count for m in mocks),
    )
    accuracy = round((q_correct / q_total) * 100, 1) if q_total > 0 else 0.0
    hours = round((sum(s.duration_mins for s in sessions) + sum(m.time_taken_mins for m in mocks)) / 60.0, 1)
    readiness = round(sum(m.ai_readiness_score for m in mocks[:5]) / len(mocks[:5]), 1) if mocks else 0.0
    pass_prob = round(sum(m.score_pct for m in mocks[:5]) / len(mocks[:5]), 1) if mocks else 0.0

    # Aggregate unique active days for streak
    unique_days = sorted({x.created_at.date() for x in sessions} | {m.created_at.date() for m in mocks}, reverse=True)
    streak = 0
    if unique_days:
        streak = 1
        for i in range(1, len(unique_days)):
            if (unique_days[i - 1] - unique_days[i]).days == 1:
                streak += 1
            else:
                break

    subject_stats = {}
    for m in mocks:
        for subj, st in (m.subject_scores_json or {}).items():
            entry = subject_stats.setdefault(subj, {"correct": 0, "total": 0})
            entry["correct"] += int(st.get("correct", 0))
            entry["total"] += int(st.get("total", 0))

    topic_stats = {}
    for a in attempts:
        subj = a.subject or "General"
        entry = subject_stats.setdefault(subj, {"correct": 0, "total": 0})
        entry["total"] += 1
        if a.is_correct:
            entry["correct"] += 1

        t_key = (subj, a.topic or "Core Topic")
        t_entry = topic_stats.setdefault(t_key, {"correct": 0, "total": 0})
        t_entry["total"] += 1
        if a.is_correct:
            t_entry["correct"] += 1

    subjects = []
    for idx, (subj_name, vals) in enumerate(subject_stats.items(), start=1):
        tot = vals["total"]
        acc = round((vals["correct"] / tot) * 100, 1) if tot > 0 else 0.0
        subjects.append(
            {
                "id": idx,
                "subject_name": subj_name,
                "accuracy_pct": acc,
                "questions_attempted": tot,
                "avg_time_secs": 45 if tot > 0 else 0,
                "completion_pct": acc,
                "confidence_score": acc,
            }
        )

    topics = []
    for idx, ((subj_name, topic_name), vals) in enumerate(topic_stats.items(), start=1):
        tot = vals["total"]
        mastery = round((vals["correct"] / tot) * 100, 1) if tot > 0 else 0.0
        topics.append(
            {
                "id": idx,
                "subject_name": subj_name,
                "topic_name": topic_name,
                "is_strong": mastery >= 75.0,
                "frequently_incorrect": mastery < 70.0,
                "mastery_pct": mastery,
            }
        )

    if not topics and subjects:
        for idx, s in enumerate(subjects, start=1):
            topics.append(
                {
                    "id": idx,
                    "subject_name": s["subject_name"],
                    "topic_name": f"{s['subject_name']} Core Assessment",
                    "is_strong": s["accuracy_pct"] >= 75.0,
                    "frequently_incorrect": s["accuracy_pct"] < 70.0,
                    "mastery_pct": s["accuracy_pct"],
                }
            )

    summary = {
        "user_id": current_user.id,
        "overall_accuracy_pct": accuracy,
        "questions_solved": q_total,
        "mock_tests_completed": len(mocks),
        "study_hours_total": hours,
        "study_streak_days": streak,
        "pass_probability_pct": pass_prob,
        "ai_readiness_score": readiness,
    }

    predicted = "Insufficient Data"
    if mocks:
        predicted = "High Pass Standard" if pass_prob >= 80 else "Passing Range" if pass_prob >= 70 else "Needs Revision"

    forecast = {
        "user_id": current_user.id,
        "target_exam": current_user.target_exam or "NCLEX-RN",
        "predicted_score": predicted,
        "pass_probability_pct": pass_prob,
        "readiness_date": (plan.target_date if plan and plan.target_date else current_user.target_exam_date or "Not scheduled"),
    }

    return summary, forecast, subjects, topics


@router.get("/overview")
def get_analytics_overview(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    summary, forecast, _, _ = _build_analytics_data(db, current_user)
    return {"status": "success", "summary": summary, "forecast": forecast}


@router.get("/subjects")
def get_subject_analytics(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _, _, subjects, _ = _build_analytics_data(db, current_user)
    return {"status": "success", "subjects": subjects}


@router.get("/topics")
def get_topic_analytics(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _, _, _, topics = _build_analytics_data(db, current_user)
    strong_topics = [t for t in topics if t["is_strong"]]
    weak_topics = [t for t in topics if t["frequently_incorrect"] or not t["is_strong"]]
    return {
        "status": "success",
        "all_topics": topics,
        "strong_topics": strong_topics,
        "weak_topics": weak_topics,
    }


@router.get("/topic-mastery")
def get_topic_mastery_alias(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _, _, _, topics = _build_analytics_data(db, current_user)
    return {
        "strong": [t for t in topics if t["is_strong"]],
        "weak": [t for t in topics if t["frequently_incorrect"] or not t["is_strong"]],
    }


@router.get("/forecast")
def get_performance_forecast(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _, forecast, _, _ = _build_analytics_data(db, current_user)
    return {"status": "success", "forecast": forecast}


@router.post("/export")
def export_performance_report(
    req: ExportReportRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    summary, _, subjects, _ = _build_analytics_data(db, current_user)
    lines = [
        "NURSEPASS PERFORMANCE REPORT",
        f"Candidate: {current_user.full_name}",
        f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}",
        f"AI Readiness Score: {summary['ai_readiness_score']}%",
        f"Pass Probability: {summary['pass_probability_pct']}%",
        f"Questions Solved: {summary['questions_solved']}",
        f"Mock Tests Completed: {summary['mock_tests_completed']}",
        f"Study Streak: {summary['study_streak_days']} Days",
        "",
        "SUBJECT DIAGNOSTICS:",
    ]
    for s in subjects:
        lines.append(f"- {s['subject_name']}: {s['accuracy_pct']}% Accuracy ({s['questions_attempted']} Qs)")

    return {
        "status": "success",
        "format": req.format,
        "report_title": f"NursePass_Performance_Report_{current_user.id}.{req.format}",
        "report_content": "\n".join(lines),
    }
