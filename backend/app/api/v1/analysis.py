import json
import base64
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...services.analysis_service import analysis_service
from ...schemas.analysis import AnalysisResponse

router = APIRouter(prefix="/analysis", tags=["Analysis"])

def _decode_base64_field(b64_data: Optional[str]) -> Optional[bytes]:
    if not b64_data:
        return None
    if "base64," in b64_data:
        _, b64_str = b64_data.split("base64,", 1)
    else:
        b64_str = b64_data
    return base64.b64decode(b64_str)


@router.post("", response_model=Dict[str, Any])
async def create_face_analysis(
    file: Optional[UploadFile] = File(None),
    image_base64: Optional[str] = Form(None),
    left_file: Optional[UploadFile] = File(None),
    left_image_base64: Optional[str] = Form(None),
    right_file: Optional[UploadFile] = File(None),
    right_image_base64: Optional[str] = Form(None),
    session_id: str = Form("guest_session"),
    preferences: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db)
):
    """
    Analyzes a compulsory front-facing photo (plus optional left/right side views)
    through the AI pipeline and returns profile + ranked recommendations.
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
        try:
            image_bytes = _decode_base64_field(image_base64)
            filename = "camera_snapshot.jpg"
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid base64 image data: {str(e)}"
            )

    if not image_bytes or len(image_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No front-facing photo provided. Please upload an image file or capture a photo with your camera."
        )

    if len(image_bytes) > 15 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image size exceeds 15MB limit. Please provide a smaller image."
        )

    # Optional side views
    left_bytes = None
    right_bytes = None
    try:
        if left_file is not None:
            left_bytes = await left_file.read()
        elif left_image_base64:
            left_bytes = _decode_base64_field(left_image_base64)
        if right_file is not None:
            right_bytes = await right_file.read()
        elif right_image_base64:
            right_bytes = _decode_base64_field(right_image_base64)
    except Exception:
        pass

    result = await analysis_service.analyze_image(
        db=db,
        image_bytes=image_bytes,
        filename=filename,
        session_id=session_id,
        customer_preferences=customer_prefs,
        left_image_bytes=left_bytes,
        right_image_bytes=right_bytes,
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
