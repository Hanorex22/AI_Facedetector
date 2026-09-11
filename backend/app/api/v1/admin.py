from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...core.config import settings
from ...services.frame_service import frame_service
from ...repositories.analysis_repository import analysis_repo
from ...schemas.frame import FrameCreate, FrameUpdate

router = APIRouter(prefix="/admin", tags=["Admin"])

@router.get("/analytics", response_model=Dict[str, Any])
async def get_admin_analytics(db: AsyncSession = Depends(get_db)):
    """Retrieve platform analytics: total scans, average quality, popular face shapes, frame catalog count."""
    return await analysis_repo.get_analytics_summary(db)


@router.post("/frames", response_model=Dict[str, Any])
async def admin_create_frame(
    payload: FrameCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new spectacle frame entry in the optical database."""
    created = await frame_service.create_frame(db, payload)
    return {
        "status": "success",
        "message": f"Frame '{created.name}' created successfully.",
        "id": created.id
    }


@router.put("/frames/{frame_id}", response_model=Dict[str, Any])
async def admin_update_frame(
    frame_id: str,
    payload: FrameUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update existing frame properties, inventory status, or pricing."""
    updated = await frame_service.update_frame(db, frame_id, payload)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Frame with ID '{frame_id}' not found."
        )
    return {
        "status": "success",
        "message": f"Frame '{updated.name}' updated successfully.",
        "id": updated.id
    }


@router.delete("/frames/{frame_id}", response_model=Dict[str, Any])
async def admin_delete_frame(
    frame_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Remove a frame from catalog."""
    success = await frame_service.delete_frame(db, frame_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Frame with ID '{frame_id}' not found."
        )
    return {
        "status": "success",
        "message": f"Frame '{frame_id}' deleted successfully."
    }


@router.get("/recommendation-rules", response_model=Dict[str, Any])
async def get_recommendation_rules():
    """Retrieve active recommendation engine weights and face-shape rules."""
    from ai.recommendation.knowledge_base import FACE_SHAPE_RULES, UNDERTONE_COLOR_RULES
    return {
        "weights": settings.get_recommendation_weights(),
        "faceShapeRules": FACE_SHAPE_RULES,
        "undertoneColorRules": UNDERTONE_COLOR_RULES
    }


@router.put("/recommendation-rules", response_model=Dict[str, Any])
async def update_recommendation_rules(weights: Dict[str, float]):
    """Update recommendation algorithm weights."""
    if "faceShape" in weights: settings.WEIGHT_FACE_SHAPE = weights["faceShape"]
    if "proportion" in weights: settings.WEIGHT_PROPORTION = weights["proportion"]
    if "size" in weights: settings.WEIGHT_SIZE = weights["size"]
    if "eyebrow" in weights: settings.WEIGHT_EYEBROW = weights["eyebrow"]
    if "skinTone" in weights: settings.WEIGHT_SKIN_TONE = weights["skinTone"]
    if "contrast" in weights: settings.WEIGHT_CONTRAST = weights["contrast"]
    if "style" in weights: settings.WEIGHT_STYLE = weights["style"]

    return {
        "status": "success",
        "message": "Recommendation algorithm weights updated.",
        "activeWeights": settings.get_recommendation_weights()
    }
