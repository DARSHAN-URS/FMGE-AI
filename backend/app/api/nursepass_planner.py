from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta

from ..database import get_db
from .nursepass_auth import get_current_user
from ..models_nursepass import (
    NursePassUserProfile,
    NursePassStudyPlan,
    NursePassPlannerTask,
    NursePassAIInsight,
    NursePassMockResultSummary,
)
from ..ai.llm_service import shared_ai_service
from ..services.openai_service import parse_ai_json

router = APIRouter(prefix="/api/v1/nursepass/planner", tags=["NursePass AI Study Planner"])


class GenerateStudyPlanRequest(BaseModel):
    exam_slug: str = "nclex-rn"
    target_date: str
    preparation_level: Optional[str] = "Intermediate"
    daily_study_hours: Optional[int] = 2
    weak_subjects: Optional[List[str]] = None


class UpdateTaskStatusRequest(BaseModel):
    status: str


def _compute_real_readiness(db: Session, user_id: str) -> float:
    results = (
        db.query(NursePassMockResultSummary)
        .filter(NursePassMockResultSummary.user_id == user_id)
        .order_by(NursePassMockResultSummary.created_at.desc())
        .limit(5)
        .all()
    )
    if not results:
        return 0.0
    return round(sum(r.ai_readiness_score for r in results) / len(results), 1)


@router.post("/generate")
async def generate_study_plan(
    req: GenerateStudyPlanRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generates a personalized AI study plan, weekly roadmap, and today's actionable tasks."""
    weak_list = req.weak_subjects or ["Pharmacology"]
    hours = max(1, req.daily_study_hours or 2)

    system_prompt = (
        f"You are an expert nursing licensure exam coach for {req.exam_slug.upper()}. "
        "Generate a realistic personalized study plan structured for the candidate's target date and daily hours.\n"
        "Return STRICT JSON: {\n"
        '  "weekly_roadmap": [{"week": 1, "title": "...", "topics": ["..."]}, ... 4 weeks],\n'
        '  "todays_tasks": [{"task_title": "...", "subject": "...", "topic": "...", '
        '"task_type": "practice|reading|mock_test|tutor|revision", "estimated_mins": 30, "priority": "high|medium|low"}],\n'
        '  "insight": {"text": "...", "action_recommendation": "..."}\n'
        "}"
    )
    user_prompt = (
        f"Target Exam: {req.exam_slug.upper()}\n"
        f"Target Date: {req.target_date}\n"
        f"Preparation Level: {req.preparation_level or 'Intermediate'}\n"
        f"Daily Study Hours: {hours}\n"
        f"Weak Subjects: {', '.join(weak_list)}"
    )

    ai_res = await shared_ai_service.generate_completion(
        prompt=user_prompt,
        system_prompt=system_prompt,
        application_type="NURSEPASS",
        temperature=0.3,
        max_tokens=1600,
        response_json=True,
    )
    raw = str(ai_res.get("completion", ""))
    try:
        parsed = parse_ai_json(raw)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI planner returned invalid JSON roadmap") from exc
    roadmap = parsed.get("weekly_roadmap") if isinstance(parsed, dict) else None
    tasks_spec = parsed.get("todays_tasks") if isinstance(parsed, dict) else None
    if not isinstance(roadmap, list) or not roadmap:
        raise HTTPException(status_code=502, detail="AI planner returned invalid study roadmap")

    existing_plan = db.query(NursePassStudyPlan).filter(NursePassStudyPlan.user_id == current_user.id).first()
    if not existing_plan:
        existing_plan = NursePassStudyPlan(
            user_id=current_user.id,
            exam_slug=req.exam_slug,
            target_date=req.target_date,
        )
        db.add(existing_plan)

    readiness = _compute_real_readiness(db, current_user.id)
    existing_plan.exam_slug = req.exam_slug
    existing_plan.target_date = req.target_date
    existing_plan.preparation_level = req.preparation_level or "Intermediate"
    existing_plan.daily_study_hours = hours
    existing_plan.weekly_roadmap_json = roadmap
    existing_plan.ai_confidence_score = readiness
    db.commit()
    db.refresh(existing_plan)

    today_str = datetime.utcnow().strftime("%Y-%m-%d")
    if isinstance(tasks_spec, list) and tasks_spec:
        # Replace unstarted today's tasks for regenerated schedule
        db.query(NursePassPlannerTask).filter(
            NursePassPlannerTask.user_id == current_user.id,
            NursePassPlannerTask.scheduled_date == today_str,
            NursePassPlannerTask.status == "pending",
        ).delete()
        for t in tasks_spec[:6]:
            db.add(
                NursePassPlannerTask(
                    plan_id=existing_plan.id,
                    user_id=current_user.id,
                    task_title=str(t.get("task_title") or "Focused Study Session"),
                    subject=str(t.get("subject") or weak_list[0]),
                    topic=str(t.get("topic") or "Core Concepts"),
                    task_type=str(t.get("task_type") or "practice"),
                    estimated_mins=int(t.get("estimated_mins") or 30),
                    priority=str(t.get("priority") or "medium"),
                    status="pending",
                    scheduled_date=today_str,
                )
            )

    insight_data = parsed.get("insight") if isinstance(parsed, dict) else None
    if isinstance(insight_data, dict) and insight_data.get("text"):
        db.add(
            NursePassAIInsight(
                user_id=current_user.id,
                insight_type="recommendation",
                insight_text=str(insight_data["text"]),
                action_recommendation=str(insight_data.get("action_recommendation") or ""),
            )
        )

    db.commit()
    db.refresh(existing_plan)

    return {"status": "success", "message": "Personalized AI study plan generated", "plan": existing_plan}


@router.get("/me")
def get_user_study_plan(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches user's persisted study plan, daily tasks, roadmap, and real countdown stats."""
    today_str = datetime.utcnow().strftime("%Y-%m-%d")

    plan = db.query(NursePassStudyPlan).filter(NursePassStudyPlan.user_id == current_user.id).first()
    tasks = (
        db.query(NursePassPlannerTask)
        .filter(
            NursePassPlannerTask.user_id == current_user.id,
            NursePassPlannerTask.scheduled_date == today_str,
        )
        .all()
    )

    if plan and plan.target_date:
        try:
            target_dt = datetime.strptime(plan.target_date, "%Y-%m-%d")
        except ValueError:
            target_dt = datetime.utcnow()
    else:
        target_dt = datetime.utcnow()

    days_remaining = max(0, (target_dt - datetime.utcnow()).days)
    weeks_remaining = round(days_remaining / 7, 1) if days_remaining > 0 else 0.0

    completed_tasks = sum(1 for t in tasks if t.status == "completed")
    daily_progress_pct = int((completed_tasks / len(tasks)) * 100) if tasks else 0
    readiness = _compute_real_readiness(db, current_user.id)

    return {
        "status": "success",
        "plan": plan,
        "countdown": {
            "target_date": plan.target_date if plan else None,
            "days_remaining": days_remaining,
            "weeks_remaining": weeks_remaining,
            "ai_readiness_score": readiness,
            "daily_progress_pct": daily_progress_pct,
        },
        "todays_tasks": tasks,
        "weekly_roadmap": plan.weekly_roadmap_json if plan else [],
    }


@router.post("/tasks/{task_id}/status")
def update_planner_task_status(
    task_id: int,
    req: UpdateTaskStatusRequest,
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Updates status of a specific study task owned by the user."""
    task = (
        db.query(NursePassPlannerTask)
        .filter(
            NursePassPlannerTask.id == task_id,
            NursePassPlannerTask.user_id == current_user.id,
        )
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    task.status = req.status
    if req.status == "completed":
        task.completed_at = datetime.utcnow()
    db.commit()

    return {"status": task.status, "task_id": task_id, "new_status": task.status}


@router.post("/reschedule-missed")
def reschedule_missed_tasks(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Moves incomplete past planner tasks to tomorrow."""
    today_str = datetime.utcnow().strftime("%Y-%m-%d")
    tomorrow_str = (datetime.utcnow() + timedelta(days=1)).strftime("%Y-%m-%d")

    missed_tasks = (
        db.query(NursePassPlannerTask)
        .filter(
            NursePassPlannerTask.user_id == current_user.id,
            NursePassPlannerTask.status.in_(["missed", "pending"]),
            NursePassPlannerTask.scheduled_date < today_str,
        )
        .all()
    )

    rescheduled_count = 0
    for task in missed_tasks:
        task.status = "rescheduled"
        task.scheduled_date = tomorrow_str
        rescheduled_count += 1

    db.commit()
    return {
        "status": "success",
        "message": f"Rescheduled {rescheduled_count} missed tasks to {tomorrow_str}",
        "rescheduled_count": rescheduled_count,
    }


@router.get("/calendar")
def get_planner_calendar(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches calendar events from user's planner tasks."""
    tasks = db.query(NursePassPlannerTask).filter(NursePassPlannerTask.user_id == current_user.id).all()
    events = [
        {
            "id": t.id,
            "title": t.task_title,
            "subject": t.subject,
            "topic": t.topic,
            "date": t.scheduled_date,
            "status": t.status,
            "estimated_mins": t.estimated_mins,
            "priority": t.priority,
        }
        for t in tasks
    ]
    return {"status": "success", "events": events}


@router.get("/insights")
def get_ai_planner_insights(
    current_user: NursePassUserProfile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches persisted AI performance insights for the user."""
    insights = (
        db.query(NursePassAIInsight)
        .filter(NursePassAIInsight.user_id == current_user.id)
        .order_by(NursePassAIInsight.created_at.desc())
        .limit(10)
        .all()
    )
    return {
        "status": "success",
        "insights": insights,
        "daily_motivation": "Stay consistent with daily practice and review every clinical rationale thoroughly.",
    }
