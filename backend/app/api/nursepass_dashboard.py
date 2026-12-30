from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta

from ..database import get_db
from .nursepass_auth import get_current_user
from ..models_nursepass import (
    NursePassUserProfile,
    NursePassSubscription,
    NursePassStudySession,
    NursePassQuestionAttempt,
    NursePassMockResultSummary,
    NursePassStudyPlanTask,
    NursePassPlannerTask,
    NursePassDashboardNotification,
    NursePassNotificationItem,
    NursePassDashboardBadge,
    NursePassAIInsight,
    NursePassChatSession,
    NursePassStudyPlan,
    NursePassUserNote,
    NursePassCertificate,
)

router = APIRouter(prefix="/api/v1/nursepass/dashboard", tags=["NursePass Student Dashboard"])


class CreateNoteRequest(BaseModel):
    topic: str
    title: str
    content_text: str
    tags: Optional[List[str]] = []


def _calculate_streak_days(dates: List[datetime]) -> int:
    if not dates:
        return 0
    unique_days = sorted({d.date() for d in dates}, reverse=True)
    today = datetime.utcnow().date()
    if unique_days[0] < today - timedelta(days=1):
        return 0
    streak = 1
    for i in range(1, len(unique_days)):
        if unique_days[i - 1] - unique_days[i] == timedelta(days=1):
            streak += 1
        else:
            break
    return streak


@router.get("/overview")
def get_dashboard_overview(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Serves student dashboard payload derived strictly from PostgreSQL user records."""
    sub = db.query(NursePassSubscription).filter(NursePassSubscription.user_id == current_user.id).first()
    plan_id = sub.plan_id.upper() if sub else "FREE"

    checklist_items = [
        {"name": "Profile Name", "done": bool(current_user.full_name)},
        {"name": "Nursing Qualification", "done": bool(current_user.qualification)},
        {"name": "Target Exam Selection", "done": bool(current_user.target_exam)},
        {"name": "Clinical Experience", "done": bool(current_user.experience)},
        {"name": "Onboarding Completed", "done": bool(current_user.onboarding_completed)},
    ]
    completed_check_count = sum(1 for item in checklist_items if item["done"])
    profile_completion_pct = int((completed_check_count / len(checklist_items)) * 100)

    sessions = db.query(NursePassStudySession).filter(NursePassStudySession.user_id == current_user.id).all()
    attempts = db.query(NursePassQuestionAttempt).filter(NursePassQuestionAttempt.user_id == current_user.id).all()
    mocks = (
        db.query(NursePassMockResultSummary)
        .filter(NursePassMockResultSummary.user_id == current_user.id)
        .order_by(NursePassMockResultSummary.created_at.desc())
        .all()
    )

    questions_from_sessions = sum(s.questions_attempted for s in sessions)
    questions_from_mocks = sum(m.total_questions for m in mocks)
    questions_solved = max(len(attempts), questions_from_sessions + questions_from_mocks)

    correct_from_mocks = sum(m.correct_count for m in mocks)
    correct_from_sessions = sum(s.questions_correct for s in sessions)
    correct_from_attempts = sum(1 for a in attempts if a.is_correct)
    total_correct = max(correct_from_attempts, correct_from_sessions + correct_from_mocks)
    avg_accuracy = round((total_correct / questions_solved) * 100, 1) if questions_solved > 0 else 0.0

    study_mins_today = sum(
        s.duration_mins for s in sessions if s.created_at.date() == datetime.utcnow().date()
    )
    study_hours = round(
        (sum(s.duration_mins for s in sessions) + sum(m.time_taken_mins for m in mocks)) / 60.0,
        1,
    )
    ai_readiness_score = (
        round(sum(m.ai_readiness_score for m in mocks[:5]) / len(mocks[:5]), 1)
        if mocks
        else 0.0
    )

    activity_dates = (
        [s.created_at for s in sessions]
        + [a.attempted_at for a in attempts]
        + [m.created_at for m in mocks]
    )
    study_streak_days = _calculate_streak_days(activity_dates)

    # Continue Learning cards from latest genuine records (nulls if none)
    latest_mock = mocks[0] if mocks else None
    latest_chat = (
        db.query(NursePassChatSession)
        .filter(NursePassChatSession.user_id == current_user.id)
        .order_by(NursePassChatSession.updated_at.desc())
        .first()
    )
    active_plan = (
        db.query(NursePassStudyPlan)
        .filter(NursePassStudyPlan.user_id == current_user.id)
        .first()
    )

    target_slug = (current_user.target_exam or "nclex-rn").lower().replace(" ", "-")
    continue_learning = {
        "last_practice": {
            "title": f"{current_user.target_exam} QBank Practice",
            "topic": attempts[-1].topic if attempts else "Start your first adaptive session",
            "progress_pct": int(avg_accuracy),
            "resume_url": f"/exams/{target_slug}/mock-setup",
        },
        "last_mock_test": {
            "title": latest_mock.test_title if latest_mock else f"Start {current_user.target_exam} Mock Test",
            "score": f"{latest_mock.score_pct}% ({latest_mock.pass_status})" if latest_mock else "No attempts yet",
            "date": latest_mock.created_at.strftime("%Y-%m-%d") if latest_mock else "Not attempted",
            "resume_url": (
                f"/exams/{latest_mock.exam_slug}/results/{latest_mock.session_id}"
                if latest_mock
                else f"/exams/{target_slug}/mock-setup"
            ),
        },
        "last_ai_chat": {
            "title": latest_chat.title if latest_chat else "NursePass AI Clinical Tutor",
            "message": f"Mode: {latest_chat.learning_mode.replace('_', ' ')}" if latest_chat else "Ask clinical pharmacology & NGN questions",
            "resume_url": "/ai-features/ai-tutor",
        },
        "last_revision": {
            "title": f"{active_plan.exam_slug.upper()} Study Roadmap" if active_plan else "Create AI Study Plan",
            "read_time": f"Target: {active_plan.target_date}" if active_plan else "Schedule not configured",
            "resume_url": "/ai-features/study-planner",
        },
    }

    # Combine dashboard tasks & today's planner tasks
    legacy_tasks = (
        db.query(NursePassStudyPlanTask)
        .filter(NursePassStudyPlanTask.user_id == current_user.id)
        .order_by(NursePassStudyPlanTask.is_completed.asc())
        .all()
    )
    planner_tasks = (
        db.query(NursePassPlannerTask)
        .filter(
            NursePassPlannerTask.user_id == current_user.id,
            NursePassPlannerTask.scheduled_date == datetime.utcnow().strftime("%Y-%m-%d"),
        )
        .all()
    )
    todays_plan = [
        {
            "id": t.id,
            "task_title": t.task_title,
            "task_type": t.task_type,
            "estimated_mins": t.estimated_mins,
            "is_completed": t.is_completed,
            "link_url": t.link_url or "/ai-features/study-planner",
            "due_date": t.due_date,
        }
        for t in legacy_tasks
    ] + [
        {
            "id": pt.id,
            "task_title": pt.task_title,
            "task_type": pt.task_type,
            "estimated_mins": pt.estimated_mins,
            "is_completed": pt.status == "completed",
            "link_url": "/ai-features/study-planner",
            "due_date": pt.scheduled_date,
        }
        for pt in planner_tasks
    ]

    # Real Subject Progress aggregated from mocks + question attempts
    subject_totals = {}
    subject_correct = {}
    for a in attempts:
        subj = a.subject or "General Nursing"
        subject_totals[subj] = subject_totals.get(subj, 0) + 1
        if a.is_correct:
            subject_correct[subj] = subject_correct.get(subj, 0) + 1
    for m in mocks:
        for subj, stats in (m.subject_scores_json or {}).items():
            tot = int(stats.get("total", 0))
            corr = int(stats.get("correct", 0))
            subject_totals[subj] = subject_totals.get(subj, 0) + tot
            subject_correct[subj] = subject_correct.get(subj, 0) + corr

    subject_progress = []
    colors = ["from-cyan-500 to-blue-500", "from-emerald-500 to-teal-500", "from-indigo-500 to-purple-500"]
    for idx, (subj, tot) in enumerate(sorted(subject_totals.items(), key=lambda kv: kv[1], reverse=True)):
        acc = round((subject_correct.get(subj, 0) / tot) * 100, 1) if tot > 0 else 0.0
        subject_progress.append(
            {
                "subject": subj,
                "progress_pct": int(acc),
                "accuracy_pct": acc,
                "questions": tot,
                "color": colors[idx % len(colors)],
            }
        )

    # Real 7-day trend from sessions/mocks/attempts
    weekly_trend = []
    for days_ago in range(6, -1, -1):
        day_dt = (datetime.utcnow() - timedelta(days=days_ago)).date()
        day_q = sum(m.total_questions for m in mocks if m.created_at.date() == day_dt) + sum(
            s.questions_attempted for s in sessions if s.created_at.date() == day_dt
        )
        day_c = sum(m.correct_count for m in mocks if m.created_at.date() == day_dt) + sum(
            s.questions_correct for s in sessions if s.created_at.date() == day_dt
        )
        day_acc = round((day_c / day_q) * 100, 1) if day_q > 0 else 0.0
        weekly_trend.append(
            {
                "day": day_dt.strftime("%a"),
                "questions": day_q,
                "accuracy": day_acc,
            }
        )

    insights = (
        db.query(NursePassAIInsight)
        .filter(NursePassAIInsight.user_id == current_user.id)
        .order_by(NursePassAIInsight.created_at.desc())
        .limit(5)
        .all()
    )
    ai_recommendations = [
        {
            "id": ins.id,
            "title": ins.insight_text,
            "tag": ins.insight_type.title(),
            "priority": "High" if ins.insight_type == "recommendation" else "Medium",
            "url": "/ai-features/study-planner",
            "action": ins.action_recommendation,
        }
        for ins in insights
    ]

    upcoming_schedule = [
        {
            "id": pt.id,
            "title": pt.task_title,
            "date": pt.scheduled_date,
            "type": pt.task_type,
        }
        for pt in db.query(NursePassPlannerTask)
        .filter(
            NursePassPlannerTask.user_id == current_user.id,
            NursePassPlannerTask.status != "completed",
        )
        .order_by(NursePassPlannerTask.scheduled_date.asc())
        .limit(5)
        .all()
    ]

    notifications = (
        db.query(NursePassNotificationItem)
        .filter(NursePassNotificationItem.user_id == current_user.id)
        .order_by(NursePassNotificationItem.created_at.desc())
        .limit(10)
        .all()
    )
    unread_notifications_count = sum(1 for n in notifications if not n.is_read)

    badges = db.query(NursePassDashboardBadge).filter(NursePassDashboardBadge.user_id == current_user.id).all()

    strong_subjects = [s["subject"] for s in subject_progress if s["accuracy_pct"] >= 75]
    weak_subjects = [s["subject"] for s in subject_progress if s["accuracy_pct"] < 75]

    days_remaining = 0
    if sub and sub.expiry_date and plan_id != "FREE":
        days_remaining = max(0, (sub.expiry_date - datetime.utcnow()).days)

    daily_goal = current_user.daily_study_goal_mins or 60
    completed_tasks_cnt = sum(1 for t in todays_plan if t["is_completed"])
    study_progress_pct = int((completed_tasks_cnt / len(todays_plan)) * 100) if todays_plan else 0

    return {
        "status": "success",
        "welcome": {
            "full_name": current_user.full_name,
            "avatar_url": current_user.avatar_url,
            "target_exam": current_user.target_exam,
            "role": current_user.role,
            "subscription_plan": plan_id,
            "study_streak_days": study_streak_days,
            "today_quote": "Consistent clinical reasoning practice strengthens bedside judgment.",
        },
        "overview_cards": {
            "target_exam": current_user.target_exam,
            "study_progress_pct": study_progress_pct,
            "daily_goal_mins": daily_goal,
            "daily_goal_progress_mins": study_mins_today,
            "questions_solved": questions_solved,
            "mock_tests_taken": len(mocks),
            "average_accuracy_pct": avg_accuracy,
            "total_study_hours": study_hours,
            "ai_readiness_score": ai_readiness_score,
        },
        "continue_learning": continue_learning,
        "todays_plan": todays_plan,
        "subject_progress": subject_progress,
        "weekly_trend": weekly_trend,
        "performance_summary": {
            "total_attempted": questions_solved,
            "correct_count": total_correct,
            "incorrect_count": max(0, questions_solved - total_correct),
            "accuracy_pct": avg_accuracy,
            "avg_time_per_question_secs": (
                int((sum(m.time_taken_mins for m in mocks) * 60) / questions_solved)
                if questions_solved > 0
                else 0
            ),
            "strong_subjects": strong_subjects,
            "weak_subjects": weak_subjects,
        },
        "ai_recommendations": ai_recommendations,
        "upcoming_schedule": upcoming_schedule,
        "notifications": notifications,
        "unread_notifications_count": unread_notifications_count,
        "achievements": badges,
        "profile_completion": {
            "percentage": profile_completion_pct,
            "checklist": checklist_items,
        },
        "subscription_widget": {
            "plan_id": plan_id,
            "status": sub.status if sub else "active",
            "days_remaining": days_remaining,
            "features_unlocked": [],
        },
    }


@router.post("/tasks/{task_id}/toggle")
def toggle_study_task(
    task_id: int,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = (
        db.query(NursePassStudyPlanTask)
        .filter(
            NursePassStudyPlanTask.id == task_id,
            NursePassStudyPlanTask.user_id == current_user.id,
        )
        .first()
    )
    if task:
        task.is_completed = not task.is_completed
        db.commit()
        return {"status": "success", "task_id": task_id, "is_completed": task.is_completed}

    planner_task = (
        db.query(NursePassPlannerTask)
        .filter(
            NursePassPlannerTask.id == task_id,
            NursePassPlannerTask.user_id == current_user.id,
        )
        .first()
    )
    if not planner_task:
        raise HTTPException(status_code=404, detail="Task not found")

    is_done = planner_task.status == "completed"
    planner_task.status = "pending" if is_done else "completed"
    planner_task.completed_at = None if is_done else datetime.utcnow()
    db.commit()
    return {"status": "success", "task_id": task_id, "is_completed": not is_done}


@router.post("/notifications/mark-read")
def mark_notifications_read(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(NursePassDashboardNotification).filter(
        NursePassDashboardNotification.user_id == current_user.id
    ).update({"is_read": True})
    db.query(NursePassNotificationItem).filter(
        NursePassNotificationItem.user_id == current_user.id
    ).update({"is_read": True})
    db.commit()
    return {"status": "success", "message": "Notifications marked as read"}


@router.get("/notes")
def get_user_notes(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notes = (
        db.query(NursePassUserNote)
        .filter(NursePassUserNote.user_id == current_user.id)
        .order_by(NursePassUserNote.created_at.desc())
        .all()
    )
    return {"status": "success", "notes": notes}


@router.post("/notes")
def create_user_note(
    req: CreateNoteRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    note = NursePassUserNote(
        user_id=current_user.id,
        topic=req.topic,
        title=req.title,
        content_text=req.content_text,
        tags=req.tags or [],
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return {"status": "success", "note": note}


@router.get("/certificates")
def get_user_certificates(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    certs = (
        db.query(NursePassCertificate)
        .filter(NursePassCertificate.user_id == current_user.id)
        .order_by(NursePassCertificate.issue_date.desc())
        .all()
    )
    return {"status": "success", "certificates": certs}
