from typing import Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...services.analysis_service import analysis_service

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])

@router.get("/{analysis_id}", response_model=List[Dict[str, Any]])
async def get_recommendations_for_analysis(
    analysis_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Retrieve ranked frame recommendations for a specific analysis session."""
    analysis = await analysis_service.get_analysis_by_id(db, analysis_id)
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis session not found."
        )
    return analysis.get("topRecommendations", [])
