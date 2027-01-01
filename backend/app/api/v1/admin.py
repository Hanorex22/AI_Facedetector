import os
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...core.config import settings
from ...core.security import require_admin
from ...services.frame_service import frame_service
from ...repositories.analysis_repository import analysis_repo
from ...schemas.frame import FrameCreate, FrameUpdate
from storage.storage_service import storage_service
from ai.lens_analysis.analyzer import frame_visual_analyzer
from ai.lens_analysis.verifier import lens_verification_service
from ai.lens_analysis.feedback import log_frame_shape_correction

ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_IMAGE_MIME_TYPES = {"image/png", "image/jpeg", "image/jpg", "image/webp"}
MAX_LENS_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_admin)],
)

@router.get("/analytics", response_model=Dict[str, Any])
async def get_admin_analytics(db: AsyncSession = Depends(get_db)):
    """Retrieve platform analytics: total scans, average quality, popular face shapes, frame catalog count."""
    return await analysis_repo.get_analytics_summary(db)


@router.post("/upload-image", response_model=Dict[str, Any])
async def admin_upload_lens_image(
    file: UploadFile = File(...),
    category: Optional[str] = Form(None),
):
    """Upload and validate a lens/frame/sunglasses image (PNG, JPG, JPEG, WEBP up to 10 MB)."""
    filename = file.filename or "lens.png"
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Allowed formats: PNG, JPG, JPEG, WEBP.",
        )
    if file.content_type and file.content_type.lower() not in ALLOWED_IMAGE_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image MIME type. Allowed formats: PNG, JPG, JPEG, WEBP.",
        )
    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )
    if len(content) > MAX_LENS_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image file exceeds maximum allowed size of 10 MB.",
        )
    subfolder = "sunglasses" if category and "sun" in category.lower() else "lenses"
    saved_url = await storage_service.save_file(content, filename, subfolder=subfolder)
    return {"status": "success", "url": saved_url, "category": "Sunglasses" if subfolder == "sunglasses" else "Normal Glasses"}


@router.post("/analyze-lens-image", response_model=Dict[str, Any])
async def admin_analyze_lens_images(
    files: List[UploadFile] = File(...),
    frame_shape: Optional[str] = Form(None),
    brand: Optional[str] = Form(None),
    category: Optional[str] = Form(None),
):
    """
    Automatically analyze 1-3 uploaded spectacle images (primary + optional additional views)
    to detect overall Frame Shape and visible design attributes (colour, material appearance,
    rim type, style, visual proportions, and suggested name/description).
    """
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one image file is required for AI visual analysis.",
        )

    image_bytes_list: List[bytes] = []
    for f in files[:3]:
        filename = f.filename or "lens.png"
        ext = os.path.splitext(filename)[1].lower()
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported image format for '{filename}'. Allowed: PNG, JPG, JPEG, WEBP.",
            )
        if f.content_type and f.content_type.lower() not in ALLOWED_IMAGE_MIME_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid image MIME type for '{filename}'.",
            )
        content = await f.read()
        if not content:
            continue
        if len(content) > MAX_LENS_IMAGE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Image '{filename}' exceeds maximum allowed size of 10 MB.",
            )
        image_bytes_list.append(content)

    if not image_bytes_list:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file(s) are empty.",
        )

    result = frame_visual_analyzer.analyze_images(
        image_bytes_list=image_bytes_list,
        frame_shape=frame_shape,
        brand=brand,
        category=category,
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=result.get("error", "Unable to analyze lens image(s)."),
        )
    return result


@router.post("/verify-lens", response_model=Dict[str, Any])
async def admin_verify_lens(
    files: Optional[List[UploadFile]] = File(None),
    existing_image_url: Optional[str] = Form(None),
    frame_id: Optional[str] = Form(None),
    shape: str = Form(""),
    brand: Optional[str] = Form(""),
    name: Optional[str] = Form(""),
    color: Optional[str] = Form(""),
    size: Optional[str] = Form("Medium"),
    material: Optional[str] = Form("Acetate"),
    style: Optional[str] = Form("Classic"),
    price: Optional[str] = Form(None),
    description: Optional[str] = Form(""),
):
    """
    Runs AI visual analysis + external product research + Admin detail comparison
    after the Admin clicks Save Changes and returns structured verification results
    for Admin approval prior to saving to the database.
    """
    image_bytes_list: List[bytes] = []
    if files:
        for f in files[:3]:
            filename = f.filename or "lens.png"
            ext = os.path.splitext(filename)[1].lower()
            if ext not in ALLOWED_IMAGE_EXTENSIONS:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Unsupported image format for '{filename}'. Allowed: PNG, JPG, JPEG, WEBP.",
                )
            if f.content_type and f.content_type.lower() not in ALLOWED_IMAGE_MIME_TYPES:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid image MIME type for '{filename}'.",
                )
            content = await f.read()
            if not content:
                continue
            if len(content) > MAX_LENS_IMAGE_BYTES:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Image '{filename}' exceeds maximum allowed size of 10 MB.",
                )
            image_bytes_list.append(content)

    # Fallback for Edit mode when primary image already exists on disk
    if not image_bytes_list and existing_image_url and existing_image_url.startswith("/storage/"):
        rel = existing_image_url[len("/storage/"):].lstrip("/\\")
        disk_path = os.path.join(settings.STORAGE_DIR, rel)
        if os.path.exists(disk_path):
            with open(disk_path, "rb") as fp:
                image_bytes_list.append(fp.read())
    if not image_bytes_list and frame_id:
        cached_frame_png = os.path.join(settings.STORAGE_DIR, "frames", f"{frame_id}.png")
        if os.path.exists(cached_frame_png):
            with open(cached_frame_png, "rb") as fp:
                image_bytes_list.append(fp.read())

    if not image_bytes_list:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Primary image is required for AI verification.",
        )

    parsed_price = None
    if price is not None and str(price).strip() != "":
        try:
            parsed_price = float(price)
        except ValueError:
            parsed_price = None

    result = await lens_verification_service.verify_product(
        image_bytes_list=image_bytes_list,
        admin_details={
            "shape": shape,
            "brand": brand,
            "name": name,
            "color": color,
            "size": size,
            "material": material,
            "style": style,
            "price": parsed_price,
            "description": description,
        },
    )
    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=result.get("error", "AI verification failed."),
        )
    return result


@router.post("/frames", response_model=Dict[str, Any])
async def admin_create_frame(
    payload: FrameCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new spectacle frame entry in the optical database."""
    created = await frame_service.create_frame(db, payload)
    comp = payload.compatibility or {}
    if isinstance(comp, dict) and comp.get("originalAiPrediction"):
        log_frame_shape_correction(
            frame_id=created.id,
            original_ai_prediction=str(comp.get("originalAiPrediction")),
            admin_confirmed_shape=str(comp.get("adminConfirmedShape") or created.shape),
            verification_status=str(comp.get("verificationStatus") or "Verified"),
            image_url=created.image_url,
            visual_proportions=comp.get("visualProportions"),
        )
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
    comp = payload.compatibility or {}
    if isinstance(comp, dict) and comp.get("originalAiPrediction"):
        log_frame_shape_correction(
            frame_id=updated.id,
            original_ai_prediction=str(comp.get("originalAiPrediction")),
            admin_confirmed_shape=str(comp.get("adminConfirmedShape") or updated.shape),
            verification_status=str(comp.get("verificationStatus") or "Verified"),
            image_url=updated.image_url,
            visual_proportions=comp.get("visualProportions"),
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
