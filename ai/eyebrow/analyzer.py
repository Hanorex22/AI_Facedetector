from abc import ABC, abstractmethod
from typing import Dict, Any, List
import math
from ..landmarks.detector import FacialLandmarkResult, LandmarkIndices

class EyebrowProfile:
    def __init__(
        self,
        shape: str, # STRAIGHT, SOFT_ARCH, HIGH_ARCH, LOW_ARCH
        thickness: str, # THIN, MEDIUM, THICK
        confidence: float,
        metrics: Dict[str, Any]
    ):
        self.shape = shape
        self.thickness = thickness
        self.confidence = confidence
        self.metrics = metrics

    def to_dict(self) -> Dict[str, Any]:
        return {
            "shape": self.shape,
            "thickness": self.thickness,
            "confidence": round(self.confidence, 2),
            "metrics": self.metrics
        }


class BaseEyebrowAnalyzer(ABC):
    @abstractmethod
    def analyze(self, landmarks: FacialLandmarkResult) -> EyebrowProfile:
        pass


class GeometricEyebrowAnalyzer(BaseEyebrowAnalyzer):
    def analyze(self, landmarks: FacialLandmarkResult) -> EyebrowProfile:
        # Left and right eyebrow landmark points
        left_pts = [landmarks.get_point(i) for i in LandmarkIndices.LEFT_BROW]
        right_pts = [landmarks.get_point(i) for i in LandmarkIndices.RIGHT_BROW]

        # Calculate arch height (peak y relative to baseline connecting inner & outer brow)
        def calc_brow_arch(pts):
            if len(pts) < 3:
                return 0.0
            start = pts[0]
            end = pts[-1]
            # Peak is min y (highest on face)
            peak_y = min(p.y for p in pts)
            base_y = (start.y + end.y) / 2.0
            arch_height = max(0.0, base_y - peak_y)
            width = math.sqrt((end.x - start.x)**2 + (end.y - start.y)**2) or 0.001
            return arch_height / width

        left_arch_ratio = calc_brow_arch(left_pts)
        right_arch_ratio = calc_brow_arch(right_pts)
        avg_arch_ratio = (left_arch_ratio + right_arch_ratio) / 2.0

        # Brow shape categorization
        if avg_arch_ratio < 0.08:
            shape = "STRAIGHT"
        elif avg_arch_ratio < 0.16:
            shape = "SOFT_ARCH"
        elif avg_arch_ratio < 0.24:
            shape = "HIGH_ARCH"
        else:
            shape = "HIGH_ARCH"

        # Brow to eye distance
        left_eye_center = landmarks.get_point(LandmarkIndices.LEFT_EYE_CENTER)
        left_brow_mid = left_pts[len(left_pts)//2]
        brow_eye_dist = abs(left_eye_center.y - left_brow_mid.y)

        # Brow thickness estimation (normalized)
        # Using typical anthropometric baseline relative to eye height
        thickness = "MEDIUM"
        if brow_eye_dist > 0.075:
            thickness = "THIN"
        elif brow_eye_dist < 0.045:
            thickness = "THICK"

        # Symmetry check
        symmetry = 1.0 - min(1.0, abs(left_arch_ratio - right_arch_ratio) * 4.0)

        metrics = {
            "archRatio": round(avg_arch_ratio, 3),
            "browToEyeDistance": round(brow_eye_dist, 3),
            "symmetryScore": round(symmetry, 2)
        }

        return EyebrowProfile(
            shape=shape,
            thickness=thickness,
            confidence=0.86,
            metrics=metrics
        )
