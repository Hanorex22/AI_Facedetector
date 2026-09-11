from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

class CustomerPreferences(BaseModel):
    style: Optional[str] = Field(None, example="Classic") # Classic, Modern, Professional, Casual, Bold, Minimal
    color: Optional[str] = Field(None, example="Dark") # Dark, Light, Metallic, Transparent, Any
    budget: Optional[str] = Field(None, example="Medium") # Low, Medium, Premium, Any


class RecommendationItem(BaseModel):
    frameId: str
    frameName: str
    brand: str
    matchScore: int
    breakdown: Dict[str, int]
    explanation: str
    image_url: Optional[str] = None
    tryon_asset_url: Optional[str] = None
    price: Optional[float] = None
    shape: Optional[str] = None
    color: Optional[str] = None
    size: Optional[str] = None
    style: Optional[str] = None


class AnalysisResponse(BaseModel):
    success: bool
    analysisId: str
    profile: Dict[str, Any]
    topRecommendations: List[RecommendationItem] = []
    errorMessage: Optional[str] = None


class AnalysisRecordResponse(BaseModel):
    id: str
    sessionId: str
    qualityScore: int
    primaryFaceShape: str
    confidence: float
    appearanceProfile: Dict[str, Any]
    createdAt: datetime

    class Config:
        from_attributes = True
