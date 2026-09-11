from abc import ABC, abstractmethod
from typing import Dict, Any
import math
from ..landmarks.detector import FacialLandmarkResult, LandmarkIndices

class FrameSizeEstimate:
    def __init__(
        self,
        category: str, # SMALL, MEDIUM, LARGE
        estimated_lens_width_mm: str,
        estimated_bridge_width_mm: str,
        estimated_temple_length_mm: str,
        face_width_category: str,
        confidence: float
    ):
        self.category = category
        self.estimated_lens_width_mm = estimated_lens_width_mm
        self.estimated_bridge_width_mm = estimated_bridge_width_mm
        self.estimated_temple_length_mm = estimated_temple_length_mm
        self.face_width_category = face_width_category
        self.confidence = confidence

    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category,
            "estimatedLensWidth": self.estimated_lens_width_mm,
            "estimatedBridgeWidth": self.estimated_bridge_width_mm,
            "estimatedTempleLength": self.estimated_temple_length_mm,
            "faceWidthCategory": self.face_width_category,
            "confidence": round(self.confidence, 2),
            "disclaimer": "Approximate recommendation — not a clinical measurement. Try frames on to confirm comfort."
        }


class BaseFrameSizeEstimator(ABC):
    @abstractmethod
    def estimate(self, landmarks: FacialLandmarkResult) -> FrameSizeEstimate:
        pass


class AnthropometricFrameSizeEstimator(BaseFrameSizeEstimator):
    def estimate(self, landmarks: FacialLandmarkResult) -> FrameSizeEstimate:
        left_cheek = landmarks.get_point(LandmarkIndices.LEFT_CHEEK)
        right_cheek = landmarks.get_point(LandmarkIndices.RIGHT_CHEEK)
        face_w = math.sqrt((right_cheek.x - left_cheek.x)**2 + (right_cheek.y - left_cheek.y)**2)

        # Categorize by normalized face width and eye span
        if face_w < 0.46:
            category = "SMALL"
            face_w_cat = "Petite / Narrow"
            lens_w = "47 - 50 mm"
            bridge_w = "16 - 18 mm"
            temple_l = "135 - 140 mm"
        elif face_w > 0.58:
            category = "LARGE"
            face_w_cat = "Broad / Wide"
            lens_w = "54 - 58 mm"
            bridge_w = "19 - 22 mm"
            temple_l = "145 - 150 mm"
        else:
            category = "MEDIUM"
            face_w_cat = "Standard / Medium"
            lens_w = "51 - 53 mm"
            bridge_w = "18 - 20 mm"
            temple_l = "140 - 145 mm"

        return FrameSizeEstimate(
            category=category,
            estimated_lens_width_mm=lens_w,
            estimated_bridge_width_mm=bridge_w,
            estimated_temple_length_mm=temple_l,
            face_width_category=face_w_cat,
            confidence=0.88
        )
