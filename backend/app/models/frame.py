from datetime import datetime
from sqlalchemy import Column, String, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from ..core.database import Base
import uuid

class Frame(Base):
    __tablename__ = "frames"

    id = Column(String(50), primary_key=True, default=lambda: f"FRAME_{uuid.uuid4().hex[:6].upper()}")
    name = Column(String(200), nullable=False, index=True)
    brand_id = Column(String(36), ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    brand = Column(String(100), nullable=True, default="")
    shape = Column(String(50), nullable=False, index=True) # Frame Shape: Round, Oval, Square, Rectangle, Wayfarer, Aviator, Cat Eye, Browline, Rimless, Geometric
    category = Column(String(50), nullable=False, default="Normal Glasses", index=True) # Normal Glasses, Sunglasses
    lens_shape = Column(String(50), nullable=True, index=True) # Lens Shape
    color = Column(String(100), nullable=False, default="Classic")
    color_family = Column(String(50), nullable=False, default="Classic", index=True) # Black, Brown, Gold, Silver, Tortoise, Crystal, Blue
    size = Column(String(20), nullable=False, default="Medium") # Small, Medium, Large
    material = Column(String(50), default="Acetate") # Acetate, Titanium, Stainless Steel, TR90
    style = Column(String(50), default="Classic") # Classic, Modern, Professional, Casual, Bold, Minimal
    gender_neutral = Column(Boolean, default=True)
    image_url = Column(String(500), nullable=False)
    additional_image_1 = Column(String(500), nullable=True)
    additional_image_2 = Column(String(500), nullable=True)
    tryon_asset_url = Column(String(500), nullable=True)
    price = Column(Float, nullable=True, default=None)
    stock_status = Column(String(30), default="IN_STOCK") # IN_STOCK, LOW_STOCK, OUT_OF_STOCK
    description = Column(Text, nullable=True)
    compatibility = Column(JSON, nullable=True) # {faceShapes: [...], undertones: [...], ...}
    is_featured = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    brand_rel = relationship("Brand", back_populates="frames")
    images = relationship("FrameImage", back_populates="frame", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="frame", cascade="all, delete-orphan")


class FrameImage(Base):
    __tablename__ = "frame_images"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    frame_id = Column(String(50), ForeignKey("frames.id", ondelete="CASCADE"), nullable=False)
    url = Column(String(500), nullable=False)
    angle = Column(String(50), default="front") # front, angle, side, model
    is_primary = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    frame = relationship("Frame", back_populates="images")
