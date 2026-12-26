from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

class FrameBase(BaseModel):
    name: Optional[str] = Field(None, example="Classic Tortoise Wayfarer")
    brand: Optional[str] = Field("", example="Ray-Ban")
    brand_id: Optional[str] = None
    shape: str = Field(..., example="Wayfarer")
    category: str = Field("Normal Glasses", example="Normal Glasses")
    lens_shape: Optional[str] = Field(None, example="Square")
    color: Optional[str] = Field("Classic", example="Havana Tortoise")
    color_family: Optional[str] = Field("Classic", example="Tortoise")
    size: str = Field("Medium", example="Medium")
    material: str = Field("Acetate", example="Acetate")
    style: str = Field("Classic", example="Classic")
    gender_neutral: bool = True
    image_url: str = Field(..., example="/frames/wayfarer_tortoise.png")
    additional_image_1: Optional[str] = None
    additional_image_2: Optional[str] = None
    tryon_asset_url: Optional[str] = None
    price: Optional[float] = Field(None, example=195.0)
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
    category: Optional[str] = None
    lens_shape: Optional[str] = None
    color: Optional[str] = None
    color_family: Optional[str] = None
    size: Optional[str] = None
    material: Optional[str] = None
    style: Optional[str] = None
    image_url: Optional[str] = None
    additional_image_1: Optional[str] = None
    additional_image_2: Optional[str] = None
    tryon_asset_url: Optional[str] = None
    price: Optional[float] = None
    stock_status: Optional[str] = None
    description: Optional[str] = None
    compatibility: Optional[Dict[str, Any]] = None
    is_featured: Optional[bool] = None


class FrameResponse(FrameBase):
    id: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class FrameFilter(BaseModel):
    shape: Optional[str] = None
    category: Optional[str] = None
    color_family: Optional[str] = None
    size: Optional[str] = None
    brand: Optional[str] = None
    style: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    sort_by: Optional[str] = "popular" # popular, price_asc, price_desc, newest
