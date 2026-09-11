from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

class FrameBase(BaseModel):
    name: str = Field(..., example="Classic Tortoise Wayfarer")
    brand: str = Field(..., example="Ray-Ban")
    brand_id: Optional[str] = None
    shape: str = Field(..., example="Wayfarer")
    color: str = Field(..., example="Havana Tortoise")
    color_family: str = Field(..., example="Tortoise")
    size: str = Field("Medium", example="Medium")
    material: str = Field("Acetate", example="Acetate")
    style: str = Field("Classic", example="Classic")
    gender_neutral: bool = True
    image_url: str = Field(..., example="/frames/wayfarer_tortoise.png")
    tryon_asset_url: Optional[str] = None
    price: float = Field(195.0, example=195.0)
    stock_status: str = Field("IN_STOCK", example="IN_STOCK")
    description: Optional[str] = None
    compatibility: Optional[Dict[str, Any]] = None
    is_featured: bool = False


class FrameCreate(FrameBase):
    pass


class FrameUpdate(BaseModel):
    name: Optional[str] = None
    brand: Optional[str] = None
    shape: Optional[str] = None
    color: Optional[str] = None
    color_family: Optional[str] = None
    size: Optional[str] = None
    material: Optional[str] = None
    style: Optional[str] = None
    price: Optional[float] = None
    stock_status: Optional[str] = None
    description: Optional[str] = None
    is_featured: Optional[bool] = None


class FrameResponse(FrameBase):
    id: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class FrameFilter(BaseModel):
    shape: Optional[str] = None
    color_family: Optional[str] = None
    size: Optional[str] = None
    brand: Optional[str] = None
    style: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    sort_by: Optional[str] = "popular" # popular, price_asc, price_desc, newest
