from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta
import time

from ..database import get_db
from .nursepass_auth import require_role
from ..models_nursepass import (
    NursePassUserProfile,
    NursePassSubscription,
    NursePassInstitution,
    NursePassTransaction,
    NursePassMockTestSession,
    NursePassChatMessage,
    NursePassAuditLog,
    NursePassFeatureFlag,
    NursePassAIConfig,
)

router = APIRouter(prefix="/api/v1/nursepass/admin", tags=["NursePass Super Admin Panel"])


class UpdateUserStatusRequest(BaseModel):
    is_suspended: Optional[bool] = None
    status: Optional[str] = None
    reason: Optional[str] = None


class ToggleFeatureFlagRequest(BaseModel):
    key: Optional[str] = None
    is_enabled: bool


class UpdateAIConfigRequest(BaseModel):
    provider: str
    model_name: str
    temperature: float = 0.7
    max_tokens: int = 2048
    cost_per_1k_tokens: float = 0.005


def _ensure_platform_catalog_configs(db: Session):
    if db.query(NursePassFeatureFlag).count() == 0:
        flags = [
            {"key": "AI_SPEAKING_COACH", "name": "AI Virtual Examiner Speaking Coach", "enabled": True, "desc": "OET Speaking evaluation studio."},
            {"key": "OET_WRITING_EVAL", "name": "AI OET Writing Evaluator", "enabled": True, "desc": "Automated OET Referral letter assessment."},
            {"key": "B2B_INSTITUTION_PORTAL", "name": "B2B Nursing College Portal", "enabled": True, "desc": "Multi-tenant seat license management."},
            {"key": "CAT_ADAPTIVE_ENGINE", "name": "NCLEX-RN Adaptive Mock Engine", "enabled": True, "desc": "Dynamic mock question difficulty scaling."},
        ]
        for f in flags:
            db.add(NursePassFeatureFlag(key=f["key"], name=f["name"], is_enabled=f["enabled"], description=f["desc"]))

    if db.query(NursePassAIConfig).count() == 0:
        db.add(NursePassAIConfig(provider="openai", model_name="gpt-4o-mini", temperature=0.3, max_tokens=2048, cost_per_1k_tokens=0.0015, is_active=True))
    db.commit()


def _compute_metrics(db: Session) -> dict:
    start_ts = time.perf_counter()
    total_users = db.query(NursePassUserProfile).count()
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    active_today = (
        db.query(NursePassUserProfile)
        .filter(NursePassUserProfile.updated_at >= today_start)
        .count()
    )
    b2b_institutions = db.query(NursePassInstitution).count()
    paid_total = (
        db.query(func.coalesce(func.sum(NursePassTransaction.amount), 0.0))
        .filter(NursePassTransaction.status == "paid")
        .scalar()
        or 0.0
    )
    daily_rev = (
        db.query(func.coalesce(func.sum(NursePassTransaction.amount), 0.0))
        .filter(
            NursePassTransaction.status == "paid",
            NursePassTransaction.created_at >= today_start,
        )
        .scalar()
        or 0.0
    )
    ai_requests_today = (
        db.query(NursePassChatMessage)
        .filter(
            NursePassChatMessage.sender == "ai",
            NursePassChatMessage.created_at >= today_start,
        )
        .count()
    )
    active_mocks = (
        db.query(NursePassMockTestSession)
        .filter(NursePassMockTestSession.status == "in_progress")
        .count()
    )
    latency_ms = round((time.perf_counter() - start_ts) * 1000, 2)

    return {
        "total_users": total_users,
        "active_users_today": active_today,
        "b2b_institutions": b2b_institutions,
        "arr": round(float(paid_total), 2),
        "daily_revenue": round(float(daily_rev), 2),
        "ai_requests_today": ai_requests_today,
        "server_uptime": "Live",
        "database_latency_ms": latency_ms,
        "active_mock_sessions": active_mocks,
    }


@router.get("/metrics")
def get_platform_metrics(
    current_user: NursePassUserProfile = Depends(require_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    _ensure_platform_catalog_configs(db)
    data = _compute_metrics(db)
    return {"status": "success", **data}


@router.get("/overview")
def get_admin_overview(
    current_user: NursePassUserProfile = Depends(require_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    _ensure_platform_catalog_configs(db)
    return {
        "status": "success",
        "metrics": _compute_metrics(db),
        "recent_users": get_admin_user_list(None, None, current_user, db)["users"][:10],
        "ai_configs": db.query(NursePassAIConfig).all(),
        "feature_flags": db.query(NursePassFeatureFlag).all(),
        "audit_logs": db.query(NursePassAuditLog).order_by(NursePassAuditLog.created_at.desc()).limit(20).all(),
    }


@router.get("/users")
def get_admin_user_list(
    role: Optional[str] = None,
    search: Optional[str] = None,
    current_user: NursePassUserProfile = Depends(require_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    """Fetches real registered user directory from PostgreSQL."""
    _ensure_platform_catalog_configs(db)
    query = db.query(NursePassUserProfile)
    if role and role.lower() != "all":
        query = query.filter(NursePassUserProfile.role.ilike(f"%{role}%"))
    if search:
        query = query.filter(
            (NursePassUserProfile.full_name.ilike(f"%{search}%"))
            | (NursePassUserProfile.email.ilike(f"%{search}%"))
        )

    profiles = query.order_by(NursePassUserProfile.created_at.desc()).all()
    subs = {
        s.user_id: s.plan_id
        for s in db.query(NursePassSubscription).all()
    }

    users = [
        {
            "user_id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role,
            "plan_id": subs.get(u.id, "free"),
            "target_exam": u.target_exam,
            "status": "suspended" if u.is_suspended else "active",
            "created_at": u.created_at.isoformat() if u.created_at else "",
        }
        for u in profiles
    ]
    return {"status": "success", "users": users, "total_count": len(users)}


@router.post("/users/{user_id}/status")
def toggle_user_status(
    user_id: str,
    req: UpdateUserStatusRequest,
    request: Request,
    current_user: NursePassUserProfile = Depends(require_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    """Persists account suspension toggle in DB and records security audit log."""
    target = db.query(NursePassUserProfile).filter(NursePassUserProfile.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    if req.is_suspended is not None:
        new_suspended = req.is_suspended
    elif req.status is not None:
        new_suspended = req.status.lower() == "suspended"
    else:
        new_suspended = not bool(target.is_suspended)

    target.is_suspended = new_suspended
    client_ip = request.client.host if request.client else "unknown"
    db.add(
        NursePassAuditLog(
            admin_user_id=current_user.id,
            action="TOGGLE_USER_STATUS",
            target_entity=f"User:{user_id}",
            ip_address=client_ip,
            details=f"User suspended={new_suspended}. Reason: {req.reason or 'Administrative Action'}",
        )
    )
    db.commit()

    return {"status": "success", "success": True, "user_id": user_id, "is_suspended": new_suspended}


@router.get("/ai-configs")
def get_ai_provider_configs(
    current_user: NursePassUserProfile = Depends(require_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    _ensure_platform_catalog_configs(db)
    configs = db.query(NursePassAIConfig).all()
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    ai_msgs_today = (
        db.query(NursePassChatMessage)
        .filter(
            NursePassChatMessage.sender == "ai",
            NursePassChatMessage.created_at >= today_start,
        )
        .count()
    )
    return {
        "status": "success",
        "configs": configs,
        "daily_tokens_consumed": ai_msgs_today * 400,
        "daily_ai_cost_usd": round(ai_msgs_today * 0.002, 4),
    }


@router.post("/ai-configs")
@router.put("/ai-configs/{provider_id}")
def update_ai_provider_config(
    req: UpdateAIConfigRequest,
    request: Request,
    provider_id: Optional[str] = None,
    current_user: NursePassUserProfile = Depends(require_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    """Updates active AI model configuration in DB."""
    db.query(NursePassAIConfig).update({"is_active": False})
    cfg = db.query(NursePassAIConfig).filter(NursePassAIConfig.provider == req.provider).first()
    if not cfg:
        cfg = NursePassAIConfig(
            provider=req.provider,
            model_name=req.model_name,
            temperature=req.temperature,
            max_tokens=req.max_tokens,
            cost_per_1k_tokens=req.cost_per_1k_tokens,
            is_active=True,
        )
        db.add(cfg)
    else:
        cfg.model_name = req.model_name
        cfg.temperature = req.temperature
        cfg.max_tokens = req.max_tokens
        cfg.cost_per_1k_tokens = req.cost_per_1k_tokens
        cfg.is_active = True

    client_ip = request.client.host if request.client else "unknown"
    db.add(
        NursePassAuditLog(
            admin_user_id=current_user.id,
            action="UPDATE_AI_CONFIG",
            target_entity=f"AIProvider:{req.provider}:{req.model_name}",
            ip_address=client_ip,
            details=f"Active AI model set to {req.provider} / {req.model_name}",
        )
    )
    db.commit()
    db.refresh(cfg)
    return {"status": "success", "config": cfg}


@router.get("/feature-flags")
def get_feature_flags(
    current_user: NursePassUserProfile = Depends(require_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    _ensure_platform_catalog_configs(db)
    flags = db.query(NursePassFeatureFlag).all()
    return {"status": "success", "feature_flags": flags}


@router.post("/feature-flags/toggle")
@router.post("/feature-flags/{flag_key}/toggle")
def toggle_feature_flag(
    req: ToggleFeatureFlagRequest,
    request: Request,
    flag_key: Optional[str] = None,
    current_user: NursePassUserProfile = Depends(require_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    target_key = flag_key or req.key
    flag = (
        db.query(NursePassFeatureFlag)
        .filter(
            (NursePassFeatureFlag.key == target_key)
            | (NursePassFeatureFlag.id == (int(target_key) if target_key and target_key.isdigit() else -1))
        )
        .first()
    )
    if not flag:
        raise HTTPException(status_code=404, detail="Feature flag not found")

    flag.is_enabled = req.is_enabled
    client_ip = request.client.host if request.client else "unknown"
    db.add(
        NursePassAuditLog(
            admin_user_id=current_user.id,
            action="TOGGLE_FEATURE_FLAG",
            target_entity=f"FeatureFlag:{flag.key}",
            ip_address=client_ip,
            details=f"Feature flag {flag.key} set to {req.is_enabled}",
        )
    )
    db.commit()
    db.refresh(flag)
    return {"status": "success", "success": True, "flag": flag}


@router.get("/audit-logs")
def get_security_audit_logs(
    current_user: NursePassUserProfile = Depends(require_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    logs = db.query(NursePassAuditLog).order_by(NursePassAuditLog.created_at.desc()).all()
    return {"status": "success", "audit_logs": logs}
