import os
import io
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...core.config import settings
from ...services.frame_service import frame_service
from ...schemas.frame import FrameResponse, FrameFilter

router = APIRouter(tags=["Frames"])

# Path where generated frame PNG assets are stored
_FRAME_ASSET_DIR = os.path.join(settings.STORAGE_DIR, "frames")

@router.get("/frames", response_model=Dict[str, Any])
async def list_frames(
    shape: Optional[str] = Query(None, description="Filter by frame shape"),
    color_family: Optional[str] = Query(None, description="Filter by color family"),
    size: Optional[str] = Query(None, description="Filter by size (Small, Medium, Large)"),
    brand: Optional[str] = Query(None, description="Filter by brand"),
    style: Optional[str] = Query(None, description="Filter by style"),
    min_price: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    sort_by: Optional[str] = Query("popular", description="Sorting: popular, price_asc, price_desc, newest"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """Retrieve catalog frames with faceted filtering and pagination."""
    filter_params = FrameFilter(
        shape=shape,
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
                "lens_shape": f.lens_shape or f.shape,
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
        "lens_shape": frame.lens_shape or frame.shape,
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
    Serve a photorealistic transparent PNG asset for the given frame.

    Checks storage/frames/{frame_id}.png first (cached).
    If not found, generates it on-demand using the FrameAssetGenerator
    and caches it to disk for future requests.

    Returns: PNG image (Content-Type: image/png)
    """
    os.makedirs(_FRAME_ASSET_DIR, exist_ok=True)
    asset_path = os.path.join(_FRAME_ASSET_DIR, f"{frame_id}.png")

    # Serve cached file if it already exists
    if os.path.exists(asset_path):
        with open(asset_path, "rb") as f:
            content = f.read()
        return StreamingResponse(
            io.BytesIO(content),
            media_type="image/png",
            headers={
                "Cache-Control": "public, max-age=86400",
                "X-Frame-Source": "cache",
            },
        )

    # Fetch frame details from database
    frame = await frame_service.get_frame(db, frame_id)
    if not frame:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Frame '{frame_id}' not found.",
        )

    # Generate PNG on-demand
    try:
        from ai.try_on.frame_asset_generator import frame_asset_gen, color_name_to_hex
        hex_color = color_name_to_hex(frame.color or "")
        img_bytes = frame_asset_gen.generate_bytes(
            shape=frame.shape or "Rectangle",
            color=hex_color,
            material=frame.material or "Acetate",
        )
        # Cache to disk
        with open(asset_path, "wb") as f:
            f.write(img_bytes)
        return StreamingResponse(
            io.BytesIO(img_bytes),
            media_type="image/png",
            headers={
                "Cache-Control": "public, max-age=86400",
                "X-Frame-Source": "generated",
            },
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Frame asset generation failed: {str(e)}",
        )
