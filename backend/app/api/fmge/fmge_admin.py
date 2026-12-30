import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...database import get_db
from ...models import Payment as AuraPayment, Profile as AuraProfile
from ...models_fmge import (
    FMGEAdminAIConfig,
    FMGEAdminFeatureFlag,
    FMGEAuditLog,
    FMGEDeviceSession,
    FMGEMockSession,
    FMGEQuestionAttempt,
    FMGETransaction,
    FMGEUserProfile,
)
from ...models_nursepass import NursePassTransaction, NursePassUserProfile
from .fmge_auth import require_fmge_role

fmge_admin_router = APIRouter(prefix="/admin", tags=["FMGE AI Super Admin Platform"])


class AIConfigUpdatePayload(BaseModel):
    provider: Optional[str] = None
    primary_model: str
    fallback_model: Optional[str] = None
    temperature: float = 0.2
    max_output_tokens: int = 4096


class FeatureFlagTogglePayload(BaseModel):
    key: str
    name: Optional[str] = None
    enabled: bool


def _log_admin_action(db: Session, admin: FMGEUserProfile, action: str, target: Optional[str] = None):
    db.add(
        FMGEAuditLog(
            id=f"log-{uuid.uuid4().hex[:10]}",
            admin_user_id=admin.id,
            action=action,
            target_entity=target,
            ip_address="verified-admin-session",
        )
    )


@fmge_admin_router.get("/overview")
def get_super_admin_overview(
    current_user: FMGEUserProfile = Depends(require_fmge_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    fmge_users = db.query(FMGEUserProfile).count()
    nursepass_users = db.query(NursePassUserProfile).count()
    aura_users = db.query(AuraProfile).count()

    fmge_paid = (
        db.query(FMGETransaction).filter(FMGETransaction.status == "PAID").all()
    )
    np_paid = (
        db.query(NursePassTransaction).filter(NursePassTransaction.status == "paid").all()
    )
    aura_paid = (
        db.query(AuraPayment).filter(AuraPayment.status == "captured").all()
    )

    fmge_revenue = sum(t.total_amount or 0.0 for t in fmge_paid)
    np_revenue = sum(t.amount or 0.0 for t in np_paid)
    aura_revenue = sum(t.amount or 0.0 for t in aura_paid)
    total_revenue = round(fmge_revenue + np_revenue + aura_revenue, 2)

    return {
        "success": True,
        "suite_metrics": {
            "total_suite_users": fmge_users + nursepass_users + aura_users,
            "total_suite_revenue_inr": total_revenue,
            "products": {
                "fmge": {"users": fmge_users, "revenue_inr": round(fmge_revenue, 2)},
                "nursepass": {"users": nursepass_users, "revenue_inr": round(np_revenue, 2)},
                "aura": {"users": aura_users, "revenue_inr": round(aura_revenue, 2)},
            },
        },
        "fmge_operations": {
            "active_students": fmge_users,
            "questions_attempted": db.query(FMGEQuestionAttempt).count(),
            "mocks_completed": db.query(FMGEMockSession).filter(FMGEMockSession.status == "completed").count(),
            "paid_transactions": len(fmge_paid),
        },
    }


@fmge_admin_router.get("/ai-models")
def get_ai_model_configs(
    current_user: FMGEUserProfile = Depends(require_fmge_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    configs = db.query(FMGEAdminAIConfig).all()
    return {
        "success": True,
        "configs": [
            {
                "id": c.id,
                "provider": c.provider,
                "primary_model": c.primary_model,
                "fallback_model": c.fallback_model,
                "temperature": c.temperature,
                "max_output_tokens": c.max_output_tokens,
                "is_active": bool(c.is_active),
            }
            for c in configs
        ],
    }


@fmge_admin_router.post("/ai-models")
def update_ai_model_config(
    payload: AIConfigUpdatePayload,
    current_user: FMGEUserProfile = Depends(require_fmge_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    cfg = db.query(FMGEAdminAIConfig).filter(FMGEAdminAIConfig.is_active == True).first()
    if not cfg:
        cfg = FMGEAdminAIConfig(
            provider=payload.provider or "Shared Multi-Provider AI Router",
            primary_model=payload.primary_model,
            fallback_model=payload.fallback_model,
            temperature=payload.temperature,
            max_output_tokens=payload.max_output_tokens,
            is_active=True,
        )
        db.add(cfg)
    else:
        if payload.provider:
            cfg.provider = payload.provider
        cfg.primary_model = payload.primary_model
        cfg.fallback_model = payload.fallback_model
        cfg.temperature = payload.temperature
        cfg.max_output_tokens = payload.max_output_tokens

    _log_admin_action(db, current_user, f"Updated AI routing primary model to {payload.primary_model}", "FMGEAdminAIConfig")
    db.commit()
    return {"success": True, "message": "AI model configuration saved to database."}


@fmge_admin_router.get("/users")
def list_fmge_users(
    search: Optional[str] = None,
    current_user: FMGEUserProfile = Depends(require_fmge_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    query = db.query(FMGEUserProfile)
    if search and search.strip():
        s = f"%{search.strip()}%"
        query = query.filter(
            (FMGEUserProfile.email.ilike(s)) | (FMGEUserProfile.full_name.ilike(s))
        )
    users = query.order_by(FMGEUserProfile.created_at.desc()).limit(100).all()
    return {
        "success": True,
        "users": [
            {
                "id": u.id,
                "email": u.email,
                "full_name": u.full_name,
                "role": u.role,
                "medical_college": u.medical_college,
                "country_of_study": u.country_of_study,
                "is_suspended": bool(u.is_suspended),
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
            for u in users
        ],
    }


@fmge_admin_router.post("/users/{user_id}/suspend")
def toggle_user_suspension(
    user_id: str,
    current_user: FMGEUserProfile = Depends(require_fmge_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    target = db.query(FMGEUserProfile).filter(FMGEUserProfile.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Target user not found.")
    target.is_suspended = not bool(target.is_suspended)
    _log_admin_action(
        db,
        current_user,
        f"{'Suspended' if target.is_suspended else 'Reinstated'} FMGE user {target.email}",
        target.id,
    )
    db.commit()
    return {"success": True, "user_id": target.id, "is_suspended": bool(target.is_suspended)}


@fmge_admin_router.get("/audit-logs")
def get_audit_logs(
    current_user: FMGEUserProfile = Depends(require_fmge_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    logs = db.query(FMGEAuditLog).order_by(FMGEAuditLog.created_at.desc()).limit(100).all()
    return {
        "success": True,
        "logs": [
            {
                "id": l.id,
                "admin_user_id": l.admin_user_id,
                "action": l.action,
                "target_entity": l.target_entity,
                "ip_address": l.ip_address,
                "created_at": l.created_at.isoformat() if l.created_at else None,
            }
            for l in logs
        ],
    }


@fmge_admin_router.get("/feature-flags")
def list_feature_flags(
    current_user: FMGEUserProfile = Depends(require_fmge_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    flags = db.query(FMGEAdminFeatureFlag).all()
    return {
        "success": True,
        "flags": [
            {
                "key": f.key,
                "name": f.name,
                "enabled": bool(f.enabled),
                "environment": f.environment,
                "updated_at": f.updated_at.isoformat() if f.updated_at else None,
            }
            for f in flags
        ],
    }


@fmge_admin_router.post("/feature-flags")
def toggle_feature_flag(
    payload: FeatureFlagTogglePayload,
    current_user: FMGEUserProfile = Depends(require_fmge_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    flag = db.query(FMGEAdminFeatureFlag).filter(FMGEAdminFeatureFlag.key == payload.key).first()
    if not flag:
        flag = FMGEAdminFeatureFlag(
            key=payload.key,
            name=payload.name or payload.key,
            enabled=payload.enabled,
            environment="Production",
        )
        db.add(flag)
    else:
        flag.enabled = payload.enabled
    _log_admin_action(db, current_user, f"Set feature flag '{payload.key}' to {payload.enabled}", payload.key)
    db.commit()
    return {"success": True, "key": flag.key, "enabled": bool(flag.enabled)}


@fmge_admin_router.get("/security-events")
def get_security_events(
    current_user: FMGEUserProfile = Depends(require_fmge_role(["platform_admin"])),
    db: Session = Depends(get_db),
):
    active_sessions = (
        db.query(FMGEDeviceSession)
        .filter(FMGEDeviceSession.is_active == True)
        .order_by(FMGEDeviceSession.last_active.desc())
        .limit(50)
        .all()
    )
    suspended_users = db.query(FMGEUserProfile).filter(FMGEUserProfile.is_suspended == True).count()
    return {
        "success": True,
        "active_sessions_count": len(active_sessions),
        "suspended_users_count": suspended_users,
        "sessions": [
            {
                "id": s.id,
                "user_id": s.user_id,
                "device": s.device,
                "ip_address": s.ip_address,
                "last_active": s.last_active.isoformat() if s.last_active else None,
            }
            for s in active_sessions
        ],
    }
