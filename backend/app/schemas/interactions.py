from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class FavoriteRequest(BaseModel):
    frameId: str
    sessionId: str

class FavoriteItem(BaseModel):
    id: str
    frameId: str
    frame: Optional[Dict[str, Any]] = None

class CompareRequest(BaseModel):
    frameIds: List[str] = Field(..., min_length=1, max_length=3)
    sessionId: str
    analysisId: Optional[str] = None

class TryOnSaveRequest(BaseModel):
    sessionId: str
    frameId: str
    capturedImageData: Optional[str] = None # data:image/png;base64,...
    adjustments: Optional[Dict[str, float]] = None
