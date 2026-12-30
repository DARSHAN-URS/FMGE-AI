from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...database import get_db
from ...models_fmge import FMGEImageAnnotation, FMGEImageCase, FMGEUserProfile
from .fmge_auth import get_fmge_current_user

fmge_images_router = APIRouter(prefix="/images", tags=["FMGE AI Medical Image Lab"])


class AnnotatePayload(BaseModel):
    x: Optional[float] = None
    y: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None
    annotation_box: Optional[Dict[str, float]] = None
    label: str = "Lesion"


def _compute_iou_pct(box_a: Dict[str, float], box_b: Dict[str, float]) -> float:
    ax1 = float(box_a.get("x", 0))
    ay1 = float(box_a.get("y", 0))
    ax2 = ax1 + max(0.0, float(box_a.get("width", 0)))
    ay2 = ay1 + max(0.0, float(box_a.get("height", 0)))

    bx1 = float(box_b.get("x", 0))
    by1 = float(box_b.get("y", 0))
    bx2 = bx1 + max(0.0, float(box_b.get("width", 0)))
    by2 = by1 + max(0.0, float(box_b.get("height", 0)))

    inter_x1 = max(ax1, bx1)
    inter_y1 = max(ay1, by1)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)

    inter_area = max(0.0, inter_x2 - inter_x1) * max(0.0, inter_y2 - inter_y1)
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter_area
    if union <= 0:
        return 0.0
    return round((inter_area / union) * 100.0, 1)


@fmge_images_router.get("/catalog")
def get_image_catalog(
    domain: Optional[str] = None,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(FMGEImageCase)
    if domain and domain.lower() != "all":
        query = query.filter(FMGEImageCase.domain.ilike(f"%{domain}%"))
    items = query.all()
    return {
        "success": True,
        "images": [
            {
                "id": item.id,
                "lab_id": item.lab_id,
                "title": item.title,
                "domain": item.domain,
                "modality": item.modality,
                "image_url": item.image_url,
                "dicom_tags": item.dicom_tags or {},
                "visual_findings": item.visual_findings or {},
            }
            for item in items
        ],
    }


@fmge_images_router.get("/compare")
def get_comparison_pairs(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    cases = db.query(FMGEImageCase).all()
    return {
        "success": True,
        "cases": [
            {
                "id": c.id,
                "title": c.title,
                "domain": c.domain,
                "modality": c.modality,
                "image_url": c.image_url,
                "visual_findings": c.visual_findings or {},
            }
            for c in cases
        ],
    }


@fmge_images_router.get("/daily-challenge")
def get_daily_image_challenge(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    cases = db.query(FMGEImageCase).order_by(FMGEImageCase.id.asc()).all()
    if not cases:
        raise HTTPException(status_code=404, detail="No medical images found in database.")
    idx = datetime.utcnow().timetuple().tm_yday % len(cases)
    c = cases[idx]
    return {
        "success": True,
        "challenge": {
            "id": c.id,
            "title": c.title,
            "domain": c.domain,
            "modality": c.modality,
            "image_url": c.image_url,
            "dicom_tags": c.dicom_tags or {},
            "visual_findings": c.visual_findings or {},
        },
    }


@fmge_images_router.get("/rapid-revision")
def get_image_rapid_revision(
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    cases = db.query(FMGEImageCase).all()
    return {
        "success": True,
        "cards": [
            {
                "id": c.id,
                "title": c.title,
                "domain": c.domain,
                "modality": c.modality,
                "image_url": c.image_url,
                "diagnosis": (c.visual_findings or {}).get("diagnosis", c.title),
                "fmge_tip": (c.visual_findings or {}).get("fmge_tip", ""),
                "summary": (c.visual_findings or {}).get("summary", ""),
            }
            for c in cases
        ],
    }


@fmge_images_router.get("/{id}")
def get_image_detail(
    id: str,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    case = (
        db.query(FMGEImageCase)
        .filter((FMGEImageCase.id == id) | (FMGEImageCase.lab_id == id))
        .first()
    )
    if not case:
        raise HTTPException(status_code=404, detail="Image case not found.")

    user_annotations = (
        db.query(FMGEImageAnnotation)
        .filter(
            FMGEImageAnnotation.user_id == current_user.id,
            FMGEImageAnnotation.image_id == case.id,
        )
        .order_by(FMGEImageAnnotation.created_at.desc())
        .all()
    )

    return {
        "success": True,
        "image": {
            "id": case.id,
            "lab_id": case.lab_id,
            "title": case.title,
            "domain": case.domain,
            "modality": case.modality,
            "image_url": case.image_url,
            "dicom_tags": case.dicom_tags or {},
            "visual_findings": case.visual_findings or {},
            "target_box": case.target_box or {},
        },
        "annotations": [
            {
                "id": a.id,
                "label": a.label,
                "annotation_box": a.annotation_box,
                "accuracy_pct": a.accuracy_pct,
                "feedback": a.feedback,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in user_annotations
        ],
    }


@fmge_images_router.post("/{id}/annotate")
def annotate_medical_image(
    id: str,
    payload: AnnotatePayload,
    current_user: FMGEUserProfile = Depends(get_fmge_current_user),
    db: Session = Depends(get_db),
):
    case = (
        db.query(FMGEImageCase)
        .filter((FMGEImageCase.id == id) | (FMGEImageCase.lab_id == id))
        .first()
    )
    if not case:
        raise HTTPException(status_code=404, detail="Image case not found.")

    user_box = payload.annotation_box or {
        "x": float(payload.x or 0),
        "y": float(payload.y or 0),
        "width": float(payload.width or 20),
        "height": float(payload.height or 20),
    }
    target_box = case.target_box or {"x": 20, "y": 20, "width": 40, "height": 40}
    iou_pct = _compute_iou_pct(user_box, target_box)

    target_diag = str((case.visual_findings or {}).get("diagnosis") or case.title)
    label_match = any(
        word in target_diag.lower()
        for word in payload.label.lower().split()
        if len(word) >= 4
    )
    combined_acc = round(min(100.0, iou_pct * 0.8 + (20.0 if label_match else 0.0)), 1)

    feedback = (
        f"Localization IoU: {iou_pct}%. "
        f"{'Diagnostic label matches key pathology.' if label_match else 'Refine diagnostic terminology to match target finding: ' + target_diag}."
    )

    ann = FMGEImageAnnotation(
        user_id=current_user.id,
        image_id=case.id,
        annotation_box=user_box,
        label=payload.label.strip() or "Annotated Region",
        accuracy_pct=combined_acc,
        feedback=feedback,
    )
    db.add(ann)
    db.commit()
    db.refresh(ann)

    return {
        "success": True,
        "annotation_id": ann.id,
        "iou_pct": iou_pct,
        "accuracy_pct": combined_acc,
        "target_box": target_box,
        "feedback": feedback,
    }
