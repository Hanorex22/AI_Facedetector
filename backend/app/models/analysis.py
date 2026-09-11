from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, Boolean, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship
from ..core.database import Base
import uuid

class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    session_id = Column(String(100), index=True, nullable=False)
    image_path = Column(String(500), nullable=True)
    quality_score = Column(Integer, default=90)
    primary_face_shape = Column(String(50), nullable=False)
    confidence = Column(Float, default=0.90)
    appearance_profile = Column(JSON, nullable=False)
    customer_preferences = Column(JSON, nullable=True)
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    recommendations = relationship("Recommendation", back_populates="analysis", cascade="all, delete-orphan")
