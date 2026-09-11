from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...services.interaction_service import interaction_service
from ...schemas.interactions import FavoriteRequest, CompareRequest, TryOnSaveRequest

router = APIRouter(tags=["Interactions"])

@router.post("/favorites", response_model=Dict[str, Any])
async def toggle_favorite(
    payload: FavoriteRequest,
    db: AsyncSession = Depends(get_db)
):
    """Toggle a frame favorite status for the current customer session."""
    return await interaction_service.toggle_favorite(db, payload.sessionId, payload.frameId)


@router.get("/favorites", response_model=List[Dict[str, Any]])
async def list_favorites(
    session_id: str = Query(..., description="Customer session ID"),
    db: AsyncSession = Depends(get_db)
):
    """List all favorited frames for a given session."""
    return await interaction_service.list_favorites(db, session_id)


@router.post("/compare", response_model=Dict[str, Any])
async def compare_frames(
    payload: CompareRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Compare up to 3 spectacle frames side-by-side.
    If analysisId is provided, matches with AI appearance scores and highlights Best Overall Match.
    """
    return await interaction_service.compare_frames(
        db=db,
        frame_ids=payload.frameIds,
        analysis_id=payload.analysisId
    )


@router.post("/try-on", response_model=Dict[str, Any])
async def save_try_on_session(
    payload: TryOnSaveRequest,
    db: AsyncSession = Depends(get_db)
):
    """Save a virtual try-on snapshot and optical alignment adjustments."""
    return await interaction_service.save_tryon(
        db=db,
        session_id=payload.sessionId,
        frame_id=payload.frameId,
        captured_data=payload.capturedImageData,
        adjustments=payload.adjustments
    )
