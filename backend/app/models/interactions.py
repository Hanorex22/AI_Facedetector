from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON
from ..core.database import Base
import uuid

class Favorite(Base):
    __tablename__ = "favorites"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    session_id = Column(String(100), index=True, nullable=False)
    frame_id = Column(String(50), ForeignKey("frames.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Comparison(Base):
    __tablename__ = "comparisons"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(100), index=True, nullable=False)
    frame_ids = Column(JSON, nullable=False) # list of up to 3 frame IDs
    created_at = Column(DateTime, default=datetime.utcnow)


class TryOnSession(Base):
    __tablename__ = "try_on_sessions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(100), index=True, nullable=False)
    frame_id = Column(String(50), ForeignKey("frames.id", ondelete="CASCADE"), nullable=False)
    captured_image_url = Column(String(500), nullable=True)
    adjustments = Column(JSON, nullable=True) # {scale, offsetY, rotation}
    created_at = Column(DateTime, default=datetime.utcnow)
