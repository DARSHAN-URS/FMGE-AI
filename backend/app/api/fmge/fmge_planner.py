from datetime import datetime, timedelta
import json
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...ai.llm_service import shared_ai_service
from ...database import get_db
from ...models_fmge import (
    FMGEMockSession,
    FMGEPlannerGoal,
    FMGEPlannerTask,
    FMGEQuestionAttempt,
    FMGEStudyPlan,
    FMGEUserProfile,
)
from ...services.openai_service import parse_ai_json
from .fmge_auth import get_fmge_current_user

fmge_planner_router = APIRouter(prefix="/study-planner", tags=["FMGE AI Study Planner Engine"])


class GeneratePlanRequest(BaseModel):
    mode: str = "Standard 120-Day"
    target_exam_date: str = "2026-12-20"
    daily_hours_target: float = 4.0
    weak_subjects: Optional[List[str]] = None


class CompleteTaskRequest(BaseModel):
    task_id: str
    completed: bool = True


class RescheduleTaskRequest(BaseModel):
    task_id: str
    new_date: Optional[str] = None
    scheduled_date: Optional[str] = None


class CreateGoalRequest(BaseModel):
    title: str
    target_value: str
    current_value: str = "0"
    deadline: str


@fmge_planner_router.get("/overview")
def get_planner_overview(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    plan = db.query(FMGEStudyPlan).filter(FMGEStudyPlan.user_id == current_user.id).first()
    tasks = (
        db.query(FMGEPlannerTask)
        .filter(FMGEPlannerTask.user_id == current_user.id)
        .order_by(FMGEPlannerTask.scheduled_date.asc())
        .all()
    )
    goals = (
        db.query(FMGEPlannerGoal)
        .filter(FMGEPlannerGoal.user_id == current_user.id)
        .all()
    )

    today_str = datetime.utcnow().strftime("%Y-%m-%d")
    completed_count = sum(1 for t in tasks if t.completed)
    total_count = len(tasks)
    completion_pct = round((completed_count / total_count) * 100.0, 1) if total_count else 0.0

    serialized_tasks = [
        {
            "id": t.id,
            "subject": t.subject,
            "title": t.title,
            "details": t.details,
            "estimated_mins": t.estimated_mins,
            "priority": t.priority,
            "task_type": t.task_type,
            "scheduled_date": t.scheduled_date,
            "completed": bool(t.completed),
        }
        for t in tasks
    ]

    return {
        "success": True,
        "active_plan": (
            {
                "id": plan.id,
                "name": plan.name,
                "mode": plan.mode,
                "target_exam_date": plan.target_exam_date,
                "daily_hours_target": plan.daily_hours_target,
                "weak_subjects": plan.weak_subjects or [],
                "roadmap": plan.roadmap or [],
                "completion_pct": completion_pct,
            }
            if plan
            else None
        ),
        "tasks": serialized_tasks,
        "daily_tasks": serialized_tasks,
        "today_tasks": [t for t in serialized_tasks if t["scheduled_date"] == today_str] or serialized_tasks[:5],
        "roadmap": plan.roadmap if plan else [],
        "goals": [
            {
                "id": g.id,
                "title": g.title,
                "target_value": g.target_value,
                "current_value": g.current_value,
                "deadline": g.deadline,
            }
            for g in goals
        ],
        "stats": {
            "completed_tasks": completed_count,
            "total_tasks": total_count,
            "completion_pct": completion_pct,
        },
    }


@fmge_planner_router.post("/generate")
async def generate_ai_study_plan(
    payload: GeneratePlanRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    weak = payload.weak_subjects or current_user.weak_subjects or ["Pharmacology", "Community Medicine", "Pathology"]
    prompt = (
        f"Generate a realistic NBE FMGE study plan in strict JSON.\n"
        f"Mode: {payload.mode}\nTarget Exam Date: {payload.target_exam_date}\n"
        f"Daily Hours Target: {payload.daily_hours_target}\nWeak Subjects: {json.dumps(weak)}\n\n"
        "Respond strictly in JSON with keys:\n"
        "- plan_name (string)\n"
        "- roadmap (list of 4 phases: {phase, duration_weeks, focus_subjects, weekly_qbank_target, description})\n"
        "- daily_tasks (list of 6 concrete initial tasks across the next 3 days: "
        "{subject, title, details, estimated_mins (int), priority ('High'|'Medium'|'Low'), task_type ('study'|'qbank'|'revision'|'mock'), day_offset (0,1,2)})"
    )

    ai_res = await shared_ai_service.generate_completion(
        prompt=prompt,
        system_prompt="You are an NBE FMGE academic strategist creating personalized study plans.",
        application_type="FMGE",
        temperature=0.25,
        max_tokens=1400,
        response_json=True,
    )
    raw = str(ai_res.get("completion", ""))
    parsed = parse_ai_json(raw)
    if not isinstance(parsed, dict) or not parsed.get("daily_tasks"):
        raise HTTPException(status_code=502, detail="AI failed to generate a valid structured study plan.")

    plan = db.query(FMGEStudyPlan).filter(FMGEStudyPlan.user_id == current_user.id).first()
    if not plan:
        plan = FMGEStudyPlan(
            id=f"plan-{uuid.uuid4().hex[:10]}",
            user_id=current_user.id,
            name=parsed.get("plan_name") or payload.mode,
            mode=payload.mode,
            target_exam_date=payload.target_exam_date,
            daily_hours_target=payload.daily_hours_target,
            weak_subjects=weak,
            roadmap=parsed.get("roadmap") or [],
        )
        db.add(plan)
    else:
        plan.name = parsed.get("plan_name") or payload.mode
        plan.mode = payload.mode
        plan.target_exam_date = payload.target_exam_date
        plan.daily_hours_target = payload.daily_hours_target
        plan.weak_subjects = weak
        plan.roadmap = parsed.get("roadmap") or []
        plan.updated_at = datetime.utcnow()

    # Clear incomplete previous tasks so the newly generated plan is clean
    db.query(FMGEPlannerTask).filter(
        FMGEPlannerTask.user_id == current_user.id,
        FMGEPlannerTask.completed == False,
    ).delete()

    today = datetime.utcnow().date()
    created_tasks = []
    for item in parsed.get("daily_tasks", []):
        offset = max(0, min(int(item.get("day_offset", 0)), 14))
        sched = (today + timedelta(days=offset)).strftime("%Y-%m-%d")
        t = FMGEPlannerTask(
            id=f"task-{uuid.uuid4().hex[:10]}",
            plan_id=plan.id,
            user_id=current_user.id,
            subject=str(item.get("subject") or "General Medicine"),
            title=str(item.get("title") or "High-Yield Review"),
            details=str(item.get("details") or ""),
            estimated_mins=int(item.get("estimated_mins") or 45),
            priority=str(item.get("priority") or "High"),
            task_type=str(item.get("task_type") or "study"),
            scheduled_date=sched,
            completed=False,
        )
        db.add(t)
        created_tasks.append(t)

    db.commit()
    return {
        "success": True,
        "plan": {
            "id": plan.id,
            "name": plan.name,
            "mode": plan.mode,
            "target_exam_date": plan.target_exam_date,
            "daily_hours_target": plan.daily_hours_target,
            "roadmap": plan.roadmap or [],
        },
        "tasks": [
            {
                "id": t.id,
                "subject": t.subject,
                "title": t.title,
                "details": t.details,
                "estimated_mins": t.estimated_mins,
                "priority": t.priority,
                "scheduled_date": t.scheduled_date,
                "completed": bool(t.completed),
            }
            for t in created_tasks
        ],
    }


def _toggle_task_completion(db: Session, current_user: FMGEUserProfile, payload: CompleteTaskRequest):
    task = (
        db.query(FMGEPlannerTask)
        .filter(FMGEPlannerTask.id == payload.task_id, FMGEPlannerTask.user_id == current_user.id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Study task not found.")
    task.completed = bool(payload.completed)
    task.completed_at = datetime.utcnow() if payload.completed else None
    db.commit()
    return {"success": True, "task_id": task.id, "completed": bool(task.completed)}


@fmge_planner_router.post("/tasks/complete")
def complete_task(
    payload: CompleteTaskRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    return _toggle_task_completion(db, current_user, payload)


@fmge_planner_router.post("/complete-task")
def complete_task_alias(
    payload: CompleteTaskRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    return _toggle_task_completion(db, current_user, payload)


@fmge_planner_router.post("/tasks/reschedule")
def reschedule_task(
    payload: RescheduleTaskRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    new_date = payload.new_date or payload.scheduled_date
    if not new_date:
        raise HTTPException(status_code=400, detail="new_date is required.")
    task = (
        db.query(FMGEPlannerTask)
        .filter(FMGEPlannerTask.id == payload.task_id, FMGEPlannerTask.user_id == current_user.id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    task.scheduled_date = new_date
    db.commit()
    return {"success": True, "task_id": task.id, "scheduled_date": task.scheduled_date}


@fmge_planner_router.get("/calendar")
def get_study_calendar(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    tasks = (
        db.query(FMGEPlannerTask)
        .filter(FMGEPlannerTask.user_id == current_user.id)
        .order_by(FMGEPlannerTask.scheduled_date.asc())
        .all()
    )
    mocks = (
        db.query(FMGEMockSession)
        .filter(FMGEMockSession.user_id == current_user.id)
        .order_by(FMGEMockSession.created_at.desc())
        .all()
    )

    events = [
        {
            "id": t.id,
            "day": t.scheduled_date,
            "title": t.title,
            "subject": t.subject,
            "type": t.task_type,
            "status": "completed" if t.completed else "upcoming",
        }
        for t in tasks
    ]
    for m in mocks[:5]:
        events.append(
            {
                "id": m.id,
                "day": m.created_at.strftime("%Y-%m-%d") if m.created_at else "",
                "title": m.title,
                "subject": "Full Mock Test",
                "type": "mock",
                "status": m.status,
            }
        )
    return {"success": True, "events": events}


@fmge_planner_router.get("/revision")
def get_spaced_repetition_queue(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    wrong_attempts = (
        db.query(FMGEQuestionAttempt)
        .filter(
            FMGEQuestionAttempt.user_id == current_user.id,
            FMGEQuestionAttempt.is_correct == False,
        )
        .order_by(FMGEQuestionAttempt.created_at.desc())
        .limit(40)
        .all()
    )

    topic_map = {}
    for att in wrong_attempts:
        key = f"{att.subject}::{att.topic or 'General'}"
        entry = topic_map.setdefault(
            key,
            {
                "id": f"rev-{len(topic_map) + 1}",
                "subject": att.subject,
                "topic": att.topic or "Core Concept",
                "missed_count": 0,
                "last_missed_at": att.created_at.isoformat() if att.created_at else None,
            },
        )
        entry["missed_count"] += 1

    return {"success": True, "revision_items": list(topic_map.values())}


@fmge_planner_router.get("/goals")
def list_study_goals(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    goals = (
        db.query(FMGEPlannerGoal)
        .filter(FMGEPlannerGoal.user_id == current_user.id)
        .order_by(FMGEPlannerGoal.created_at.desc())
        .all()
    )
    return {
        "success": True,
        "goals": [
            {
                "id": g.id,
                "title": g.title,
                "target_value": g.target_value,
                "current_value": g.current_value,
                "deadline": g.deadline,
            }
            for g in goals
        ],
    }


@fmge_planner_router.post("/goals")
def create_study_goal(
    payload: CreateGoalRequest,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    goal = FMGEPlannerGoal(
        id=f"goal-{uuid.uuid4().hex[:10]}",
        user_id=current_user.id,
        title=payload.title.strip(),
        target_value=payload.target_value.strip(),
        current_value=payload.current_value.strip(),
        deadline=payload.deadline.strip(),
    )
    db.add(goal)
    db.commit()
    return {
        "success": True,
        "goal": {
            "id": goal.id,
            "title": goal.title,
            "target_value": goal.target_value,
            "current_value": goal.current_value,
            "deadline": goal.deadline,
        },
    }
