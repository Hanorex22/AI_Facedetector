import os
import io
import json
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...core.config import settings
from ...services.frame_service import frame_service
from ...schemas.frame import FrameResponse, FrameFilter
from ai.try_on.frame_processor import prepare_uploaded_tryon_png, compute_tryon_anchors_from_rgba

router = APIRouter(tags=["Frames"])

# Path where processed/generated try-on frame PNG assets are cached
_FRAME_ASSET_DIR = os.path.join(settings.STORAGE_DIR, "frames")
_ASSET_CACHE_VERSION = "v5"

@router.get("/frames", response_model=Dict[str, Any])
async def list_frames(
    shape: Optional[str] = Query(None, description="Filter by frame shape"),
    category: Optional[str] = Query(None, description="Filter by eyewear category (Normal Glasses, Sunglasses)"),
    color_family: Optional[str] = Query(None, description="Filter by color family"),
    size: Optional[str] = Query(None, description="Filter by size (Small, Medium, Large)"),
    brand: Optional[str] = Query(None, description="Filter by brand"),
    style: Optional[str] = Query(None, description="Filter by style"),
    min_price: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    sort_by: Optional[str] = Query("popular", description="Sorting: popular, price_asc, price_desc, newest"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db)
):
    """Retrieve catalog frames with faceted filtering and pagination."""
    filter_params = FrameFilter(
        shape=shape,
        category=category,
        color_family=color_family,
        size=size,
        brand=brand,
        style=style,
        min_price=min_price,
        max_price=max_price,
        sort_by=sort_by
    )
    result = await frame_service.list_frames(db, filter_params, skip, limit)
    return {
        "items": [
            {
                "id": f.id,
                "name": f.name,
                "brand": f.brand or "",
                "shape": f.shape,
                "category": getattr(f, "category", None) or "Normal Glasses",
                "color": f.color,
                "color_family": f.color_family,
                "size": f.size,
                "material": f.material,
                "style": f.style,
                "price": f.price,
                "image_url": f.image_url,
                "additional_image_1": f.additional_image_1,
                "additional_image_2": f.additional_image_2,
                "tryon_asset_url": f.tryon_asset_url or f.image_url,
                "stock_status": f.stock_status,
                "description": f.description,
                "compatibility": f.compatibility or {},
                "is_featured": f.is_featured
            }
            for f in result["items"]
        ],
        "total": result["total"],
        "skip": result["skip"],
        "limit": result["limit"]
    }


@router.get("/frames/{frame_id}", response_model=Dict[str, Any])
async def get_frame(
    frame_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Retrieve single frame specification and compatibility metadata."""
    frame = await frame_service.get_frame(db, frame_id)
    if not frame:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Frame with ID '{frame_id}' not found."
        )
    return {
        "id": frame.id,
        "name": frame.name,
        "brand": frame.brand or "",
        "shape": frame.shape,
        "category": getattr(frame, "category", None) or "Normal Glasses",
        "color": frame.color,
        "color_family": frame.color_family,
        "size": frame.size,
        "material": frame.material,
        "style": frame.style,
        "price": frame.price,
        "image_url": frame.image_url,
        "additional_image_1": frame.additional_image_1,
        "additional_image_2": frame.additional_image_2,
        "tryon_asset_url": frame.tryon_asset_url or frame.image_url,
        "stock_status": frame.stock_status,
        "description": frame.description,
        "compatibility": frame.compatibility or {},
        "is_featured": frame.is_featured
    }


@router.get("/categories", response_model=Dict[str, List[str]])
async def get_categories(db: AsyncSession = Depends(get_db)):
    """Retrieve available filter categories and faceted distinct values."""
    return await frame_service.get_categories_and_facets(db)


@router.get("/frames/{frame_id}/asset")
async def get_frame_asset(
    frame_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Serve a clean transparent PNG overlay asset for the exact selected database frame.

    When the Admin uploaded a product image (/storage/...), processes that exact
    product image cleanly (background isolation + aspect-preserving crop) without
    substituting synthetic or unrelated spectacles. If an uploaded image file is
    missing or unusable, returns an explicit error instead of substituting another frame.
    """
    frame = await frame_service.get_frame(db, frame_id)
    if not frame:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Frame '{frame_id}' not found.",
        )

    os.makedirs(_FRAME_ASSET_DIR, exist_ok=True)
    asset_path = os.path.join(_FRAME_ASSET_DIR, f"{frame_id}.png")
    meta_path = os.path.join(_FRAME_ASSET_DIR, f"{frame_id}.meta")
    anchors_path = os.path.join(_FRAME_ASSET_DIR, f"{frame_id}.anchors.json")

    frame_cat = getattr(frame, "category", None) or "Normal Glasses"
    img_url = (frame.image_url or "").strip()
    is_uploaded_storage = img_url.startswith("/storage/")

    upload_path = None
    source_mtime = "0"
    if is_uploaded_storage:
        rel_path = img_url[len("/storage/"):].lstrip("/\\")
        upload_path = os.path.join(settings.STORAGE_DIR, rel_path)
        if not os.path.exists(upload_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Uploaded product image for '{frame.name}' is missing from storage.",
            )
        source_mtime = str(os.path.getmtime(upload_path))

    cache_sig = "|".join([
        _ASSET_CACHE_VERSION,
        img_url,
        frame_cat,
        str(frame.shape or ""),
        str(frame.color or ""),
        str(frame.material or ""),
        source_mtime,
    ])

    # Serve verified up-to-date cached asset if signature matches
    if os.path.exists(asset_path) and os.path.exists(meta_path):
        try:
            with open(meta_path, "r", encoding="utf-8") as mf:
                if mf.read().strip() == cache_sig:
                    with open(asset_path, "rb") as f:
                        content = f.read()
                    return StreamingResponse(
                        io.BytesIO(content),
                        media_type="image/png",
                        headers={
                            "Cache-Control": "public, max-age=60, must-revalidate",
                            "X-Frame-Source": "uploaded-cache" if is_uploaded_storage else "catalog-cache",
                        },
                    )
        except Exception:
            pass

    anchors: Dict[str, Any] = {}
    if is_uploaded_storage and upload_path:
        img_bytes, proc_meta = prepare_uploaded_tryon_png(upload_path, category=frame_cat)
        if not img_bytes:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=proc_meta.get("reason") or "Unable to process uploaded spectacle image for virtual try-on.",
            )
        anchors = proc_meta.get("anchors") or {}
        source_header = "uploaded"
    else:
        # Seeded catalog frames whose image_url is virtual (/frames/*.png)
        try:
            import numpy as np
            from PIL import Image
            from ai.try_on.frame_asset_generator import frame_asset_gen, color_name_to_hex
            hex_color = color_name_to_hex(frame.color or "")
            img_bytes = frame_asset_gen.generate_bytes(
                shape=frame.shape or "Rectangle",
                color=hex_color,
                material=frame.material or "Acetate",
                category=frame_cat,
            )
            rgba = np.array(Image.open(io.BytesIO(img_bytes)).convert("RGBA"))
            anchors = compute_tryon_anchors_from_rgba(rgba)
            source_header = "generated-catalog"
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Frame asset generation failed: {str(e)}",
            )

    with open(asset_path, "wb") as f:
        f.write(img_bytes)
    with open(meta_path, "w", encoding="utf-8") as mf:
        mf.write(cache_sig)
    with open(anchors_path, "w", encoding="utf-8") as af:
        json.dump(anchors, af)

    return StreamingResponse(
        io.BytesIO(img_bytes),
        media_type="image/png",
        headers={
            "Cache-Control": "no-cache",
            "X-Frame-Source": source_header,
        },
    )


@router.get("/frames/{frame_id}/asset-meta", response_model=Dict[str, Any])
async def get_frame_asset_meta(
    frame_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Return exact normalized Try-On anchor metadata (leftLens, rightLens, bridge,
    lensCenterDistNorm, eyeLineYNorm, aspectRatio) computed from the frame's
    processed transparent PNG overlay.
    """
    frame = await frame_service.get_frame(db, frame_id)
    if not frame:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Frame '{frame_id}' not found.",
        )

    anchors_path = os.path.join(_FRAME_ASSET_DIR, f"{frame_id}.anchors.json")
    asset_path = os.path.join(_FRAME_ASSET_DIR, f"{frame_id}.png")
    meta_path = os.path.join(_FRAME_ASSET_DIR, f"{frame_id}.meta")

    if not (os.path.exists(anchors_path) and os.path.exists(asset_path) and os.path.exists(meta_path)):
        # Ensure asset & anchors are generated
        await get_frame_asset(frame_id=frame_id, db=db)

    try:
        with open(anchors_path, "r", encoding="utf-8") as af:
            anchors = json.load(af)
    except Exception:
        anchors = {}

    return {
        "frameId": frame_id,
        "category": getattr(frame, "category", None) or "Normal Glasses",
        "anchors": anchors,
    }
