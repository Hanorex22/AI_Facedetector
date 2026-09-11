from abc import ABC, abstractmethod
from typing import Dict, Any
import math
from ..landmarks.detector import FacialLandmarkResult, LandmarkIndices

class EyeProfile:
    def __init__(
        self,
        spacing_category: str, # CLOSE_SET, BALANCED, WIDE_SET
        estimated_ipd_mm: float,
        eye_level_tilt_deg: float,
        symmetry_score: float,
        metrics: Dict[str, Any]
    ):
        self.spacing_category = spacing_category
        self.estimated_ipd_mm = estimated_ipd_mm
        self.eye_level_tilt_deg = eye_level_tilt_deg
        self.symmetry_score = symmetry_score
        self.metrics = metrics

    def to_dict(self) -> Dict[str, Any]:
        return {
            "spacingCategory": self.spacing_category,
            "estimatedIpdMm": round(self.estimated_ipd_mm, 1),
            "ipdNotice": "Estimated — for aesthetic frame sizing only, not clinical prescription",
            "eyeLevelTiltDeg": round(self.eye_level_tilt_deg, 2),
            "symmetryScore": round(self.symmetry_score, 2),
            "metrics": {k: round(v, 3) if isinstance(v, float) else v for k, v in self.metrics.items()}
        }


class BaseEyeAnalyzer(ABC):
    @abstractmethod
    def analyze(self, landmarks: FacialLandmarkResult) -> EyeProfile:
        pass


class GeometricEyeAnalyzer(BaseEyeAnalyzer):
    def analyze(self, landmarks: FacialLandmarkResult) -> EyeProfile:
        left_center = landmarks.get_point(LandmarkIndices.LEFT_EYE_CENTER)
        right_center = landmarks.get_point(LandmarkIndices.RIGHT_EYE_CENTER)
        left_inner = landmarks.get_point(LandmarkIndices.LEFT_EYE_INNER)
        right_inner = landmarks.get_point(LandmarkIndices.RIGHT_EYE_INNER)
        left_outer = landmarks.get_point(LandmarkIndices.LEFT_EYE_OUTER)
        right_outer = landmarks.get_point(LandmarkIndices.RIGHT_EYE_OUTER)

        # Distance between eye centers (normalized)
        ipd_norm = math.sqrt((right_center.x - left_center.x)**2 + (right_center.y - left_center.y)**2)
        
        # Approximate IPD in mm using standard human anthropometric facial width calibration
        # Average adult IPD is ~63mm (typically 58-70mm).
        # We estimate mm using facial normalization
        left_cheek = landmarks.get_point(LandmarkIndices.LEFT_CHEEK)
        right_cheek = landmarks.get_point(LandmarkIndices.RIGHT_CHEEK)
        face_width_norm = math.sqrt((right_cheek.x - left_cheek.x)**2 + (right_cheek.y - left_cheek.y)**2) or 0.001
        
        # Typical bizygomatic width is ~135mm
        estimated_ipd_mm = max(56.0, min(72.0, (ipd_norm / face_width_norm) * 135.0))

        # Intercanthal distance (inner corner to inner corner) vs single eye width
        inner_dist = math.sqrt((right_inner.x - left_inner.x)**2 + (right_inner.y - left_inner.y)**2)
        left_eye_w = math.sqrt((left_inner.x - left_outer.x)**2 + (left_inner.y - left_outer.y)**2)
        right_eye_w = math.sqrt((right_inner.x - right_outer.x)**2 + (right_inner.y - right_outer.y)**2)
        avg_eye_w = (left_eye_w + right_eye_w) / 2.0 or 0.001

        spacing_ratio = inner_dist / avg_eye_w
        if spacing_ratio < 0.90:
            spacing = "CLOSE_SET"
        elif spacing_ratio > 1.15:
            spacing = "WIDE_SET"
        else:
            spacing = "BALANCED"

        # Eye tilt / cant
        dx = (right_center.x - left_center.x) * landmarks.image_width
        dy = (right_center.y - left_center.y) * landmarks.image_height
        tilt_deg = math.degrees(math.atan2(dy, dx))

        # Vertical alignment symmetry
        symmetry = 1.0 - min(1.0, abs(dy) / (landmarks.image_height * 0.05))

        metrics = {
            "intercanthalRatio": spacing_ratio,
            "normalizedIpd": ipd_norm,
            "faceWidthRatio": ipd_norm / face_width_norm
        }

        return EyeProfile(
            spacing_category=spacing,
            estimated_ipd_mm=estimated_ipd_mm,
            eye_level_tilt_deg=tilt_deg,
            symmetry_score=symmetry,
            metrics=metrics
        )
