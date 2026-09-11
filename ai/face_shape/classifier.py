from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Tuple
import math
from ..landmarks.detector import FacialLandmarkResult, LandmarkIndices

class FaceShapeProfile:
    def __init__(
        self,
        primary_shape: str,
        confidence: float,
        scores: Dict[str, float],
        secondary_shape: Optional[str] = None,
        measurements: Optional[Dict[str, float]] = None
    ):
        self.primary_shape = primary_shape
        self.confidence = confidence
        self.scores = scores
        self.secondary_shape = secondary_shape
        self.measurements = measurements or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "primaryShape": self.primary_shape,
            "secondaryShape": self.secondary_shape,
            "confidence": round(self.confidence, 3),
            "scores": {k: round(v, 3) for k, v in self.scores.items()},
            "measurements": {k: round(v, 3) for k, v in self.measurements.items()}
        }


class BaseFaceShapeAnalyzer(ABC):
    @abstractmethod
    def analyze(self, landmarks: FacialLandmarkResult) -> FaceShapeProfile:
        pass


class GeometricFaceShapeAnalyzer(BaseFaceShapeAnalyzer):
    """
    Computes anthropometric facial ratios from landmarks to classify face shape
    into ROUND, OVAL, SQUARE, RECTANGLE, HEART, DIAMOND, or TRIANGLE.
    """
    def analyze(self, landmarks: FacialLandmarkResult) -> FaceShapeProfile:
        # Extract normalized coordinates
        top = landmarks.get_point(LandmarkIndices.FOREHEAD_TOP)
        chin = landmarks.get_point(LandmarkIndices.CHIN_TIP)
        left_cheek = landmarks.get_point(LandmarkIndices.LEFT_CHEEK)
        right_cheek = landmarks.get_point(LandmarkIndices.RIGHT_CHEEK)
        left_temple = landmarks.get_point(LandmarkIndices.LEFT_TEMPLE)
        right_temple = landmarks.get_point(LandmarkIndices.RIGHT_TEMPLE)
        left_jaw = landmarks.get_point(LandmarkIndices.LEFT_JAW_ANGLE)
        right_jaw = landmarks.get_point(LandmarkIndices.RIGHT_JAW_ANGLE)

        # Distances
        face_length = math.sqrt((chin.x - top.x)**2 + (chin.y - top.y)**2)
        cheekbone_width = math.sqrt((right_cheek.x - left_cheek.x)**2 + (right_cheek.y - left_cheek.y)**2)
        forehead_width = math.sqrt((right_temple.x - left_temple.x)**2 + (right_temple.y - left_temple.y)**2)
        jaw_width = math.sqrt((right_jaw.x - left_jaw.x)**2 + (right_jaw.y - left_jaw.y)**2)

        # Safe guards against division by zero
        cheekbone_width = max(cheekbone_width, 0.001)
        forehead_width = max(forehead_width, 0.001)
        jaw_width = max(jaw_width, 0.001)

        # Key Ratios
        elongation_ratio = face_length / cheekbone_width # Length to width
        forehead_to_cheek = forehead_width / cheekbone_width
        jaw_to_cheek = jaw_width / cheekbone_width
        jaw_to_forehead = jaw_width / forehead_width

        # Jaw angle estimation (sharpness/squareness vs softness)
        # Angle at left jaw: vector from chin to left_jaw, and left_jaw to left_temple
        v1 = (left_jaw.x - chin.x, left_jaw.y - chin.y)
        v2 = (left_temple.x - left_jaw.x, left_temple.y - left_jaw.y)
        dot = v1[0]*v2[0] + v1[1]*v2[1]
        mag1 = math.sqrt(v1[0]**2 + v1[1]**2) or 0.001
        mag2 = math.sqrt(v2[0]**2 + v2[1]**2) or 0.001
        cos_angle = max(-1.0, min(1.0, dot / (mag1 * mag2)))
        jaw_angle_deg = math.degrees(math.acos(cos_angle))

        measurements = {
            "faceLength": face_length,
            "cheekboneWidth": cheekbone_width,
            "foreheadWidth": forehead_width,
            "jawWidth": jaw_width,
            "elongationRatio": elongation_ratio,
            "foreheadToCheekRatio": forehead_to_cheek,
            "jawToCheekRatio": jaw_to_cheek,
            "jawToForeheadRatio": jaw_to_forehead,
            "jawAngleDegrees": jaw_angle_deg
        }

        # Calculate shape affinity scores (0.0 to 1.0)
        scores = {}

        # 1. ROUND:
        # Elongation ~ 1.05 - 1.25, jaw ~ cheek (soft), forehead ~ cheek
        round_len = math.exp(-((elongation_ratio - 1.15) ** 2) / (2 * (0.12 ** 2)))
        round_jaw = math.exp(-((jaw_to_cheek - 0.82) ** 2) / (2 * (0.10 ** 2)))
        scores["ROUND"] = 0.55 * round_len + 0.45 * round_jaw

        # 2. OVAL:
        # Elongation ~ 1.35 - 1.52, forehead slightly wider or equal to jaw, cheekbone is widest
        oval_len = math.exp(-((elongation_ratio - 1.42) ** 2) / (2 * (0.12 ** 2)))
        oval_jaw = math.exp(-((jaw_to_cheek - 0.74) ** 2) / (2 * (0.08 ** 2)))
        oval_forehead = math.exp(-((forehead_to_cheek - 0.84) ** 2) / (2 * (0.08 ** 2)))
        scores["OVAL"] = 0.40 * oval_len + 0.35 * oval_jaw + 0.25 * oval_forehead

        # 3. SQUARE:
        # Elongation ~ 1.05 - 1.25, jaw is prominent and wide (jaw_to_cheek ~ 0.88 - 0.98), jaw angle sharper
        square_len = math.exp(-((elongation_ratio - 1.18) ** 2) / (2 * (0.12 ** 2)))
        square_jaw = math.exp(-((jaw_to_cheek - 0.92) ** 2) / (2 * (0.08 ** 2)))
        square_forehead = math.exp(-((forehead_to_cheek - 0.90) ** 2) / (2 * (0.08 ** 2)))
        scores["SQUARE"] = 0.35 * square_len + 0.45 * square_jaw + 0.20 * square_forehead

        # 4. RECTANGLE / OBLONG:
        # Elongation > 1.50, jaw and forehead wide, face long
        oblong_len = 1.0 / (1.0 + math.exp(-6.0 * (elongation_ratio - 1.50)))
        oblong_jaw = math.exp(-((jaw_to_cheek - 0.86) ** 2) / (2 * (0.10 ** 2)))
        scores["RECTANGLE"] = 0.60 * oblong_len + 0.40 * oblong_jaw

        # 5. HEART:
        # Forehead wide (forehead_to_cheek > 0.88), jaw narrow/tapered (jaw_to_cheek < 0.70)
        heart_forehead = 1.0 / (1.0 + math.exp(-8.0 * (forehead_to_cheek - 0.85)))
        heart_jaw = 1.0 / (1.0 + math.exp(8.0 * (jaw_to_cheek - 0.72)))
        scores["HEART"] = 0.50 * heart_forehead + 0.50 * heart_jaw

        # 6. DIAMOND:
        # Cheekbones clearly wider than forehead and jaw (forehead_to_cheek < 0.78, jaw_to_cheek < 0.72)
        diamond_cheek = math.exp(-((forehead_to_cheek - 0.72) ** 2) / (2 * (0.08 ** 2)))
        diamond_jaw = math.exp(-((jaw_to_cheek - 0.68) ** 2) / (2 * (0.08 ** 2)))
        scores["DIAMOND"] = 0.50 * diamond_cheek + 0.50 * diamond_jaw

        # 7. TRIANGLE / BASE-DOWN:
        # Jaw is wider than forehead (jaw_to_forehead > 1.12)
        triangle_jaw = 1.0 / (1.0 + math.exp(-8.0 * (jaw_to_forehead - 1.08)))
        scores["TRIANGLE"] = triangle_jaw

        # Normalize scores to pseudo-probabilities via softmax or sum
        total = sum(scores.values()) or 1.0
        norm_scores = {k: v / total for k, v in scores.items()}

        # Sort shapes by descending score
        sorted_shapes = sorted(norm_scores.items(), key=lambda x: x[1], reverse=True)
        primary_shape, primary_conf = sorted_shapes[0]
        second_conf = sorted_shapes[1][1] if len(sorted_shapes) > 1 else 0.0
        margin = primary_conf - second_conf

        # Calibrated confidence (between 0.72 and 0.94 based on dominance margin)
        calibrated_conf = min(0.94, max(0.72, 0.70 + margin * 1.5))

        secondary_shape = None
        if len(sorted_shapes) > 1 and margin < 0.10:
            secondary_shape = sorted_shapes[1][0]

        return FaceShapeProfile(
            primary_shape=primary_shape,
            confidence=calibrated_conf,
            scores=norm_scores,
            secondary_shape=secondary_shape,
            measurements=measurements
        )
