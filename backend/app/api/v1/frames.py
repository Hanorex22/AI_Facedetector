from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.database import get_db
from ...services.frame_service import frame_service
from ...schemas.frame import FrameResponse, FrameFilter

router = APIRouter(tags=["Frames"])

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
                "brand": f.brand,
                "shape": f.shape,
                "color": f.color,
                "color_family": f.color_family,
                "size": f.size,
                "material": f.material,
                "style": f.style,
                "price": f.price,
                "image_url": f.image_url,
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
        "brand": frame.brand,
        "shape": frame.shape,
        "color": frame.color,
        "color_family": frame.color_family,
        "size": frame.size,
        "material": frame.material,
        "style": frame.style,
        "price": frame.price,
        "image_url": frame.image_url,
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
