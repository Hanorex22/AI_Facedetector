import json
import base64
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...services.analysis_service import analysis_service
from ...schemas.analysis import AnalysisResponse

router = APIRouter(prefix="/analysis", tags=["Analysis"])

@router.post("", response_model=Dict[str, Any])
async def create_face_analysis(
    file: Optional[UploadFile] = File(None),
    image_base64: Optional[str] = Form(None),
    session_id: str = Form("guest_session"),
    preferences: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db)
):
    """
    Analyzes an uploaded face image or camera snapshot through the 10-stage AI pipeline.
    Returns: analysisId, face shape, proportions, eyebrow profile, skin tone, undertone,
    facial contrast, recommended frame sizes, colors, shapes, and ranked frame recommendations.
    """
    customer_prefs = None
    if preferences:
        try:
            customer_prefs = json.loads(preferences)
        except Exception:
            customer_prefs = None

    image_bytes = None
    filename = "face.jpg"

    if file is not None:
        filename = file.filename or "upload.jpg"
        image_bytes = await file.read()
    elif image_base64:
        # Base64 string from camera canvas snapshot
        try:
            if "base64," in image_base64:
                _, b64_str = image_base64.split("base64,", 1)
            else:
                b64_str = image_base64
            image_bytes = base64.b64decode(b64_str)
            filename = "camera_snapshot.jpg"
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid base64 image data: {str(e)}"
            )

    if not image_bytes or len(image_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No photo provided. Please upload an image file or capture a photo with your camera."
        )

    if len(image_bytes) > 15 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image size exceeds 15MB limit. Please provide a smaller image."
        )

    result = await analysis_service.analyze_image(
        db=db,
        image_bytes=image_bytes,
        filename=filename,
        session_id=session_id,
        customer_preferences=customer_prefs
    )

    if not result.get("success", False):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=result.get("errorMessage", "Analysis could not be completed.")
        )

    return result


@router.get("/{analysis_id}", response_model=Dict[str, Any])
async def get_face_analysis(
    analysis_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Retrieve an existing facial analysis session with complete profile and top frame recommendations."""
    record = await analysis_service.get_analysis_by_id(db, analysis_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis session not found or has been expired/deleted."
        )
    return record


@router.delete("/{analysis_id}")
async def delete_face_analysis(
    analysis_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Privacy feature: 'Delete My Photo / Analysis'.
    Purges temporary stored facial image and marks analysis record deleted.
    """
    success = await analysis_service.delete_analysis_for_privacy(db, analysis_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis session not found."
        )
    return {"status": "success", "message": "Photo and analysis profile successfully deleted."}
