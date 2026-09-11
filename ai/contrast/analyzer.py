from abc import ABC, abstractmethod
from typing import Dict, Any, List
import numpy as np
import cv2
from ..landmarks.detector import FacialLandmarkResult, LandmarkIndices

class ContrastProfile:
    def __init__(
        self,
        level: str, # LOW, MEDIUM, HIGH
        contrast_score: float, # 0.0 to 1.0
        recommended_intensities: List[str],
        recommended_color_palettes: List[str]
    ):
        self.level = level
        self.contrast_score = contrast_score
        self.recommended_intensities = recommended_intensities
        self.recommended_color_palettes = recommended_color_palettes

    def to_dict(self) -> Dict[str, Any]:
        return {
            "level": self.level,
            "contrastScore": round(self.contrast_score, 2),
            "recommendedIntensities": self.recommended_intensities,
            "recommendedColorPalettes": self.recommended_color_palettes
        }


class BaseContrastAnalyzer(ABC):
    @abstractmethod
    def analyze(self, image: np.ndarray, landmarks: FacialLandmarkResult) -> ContrastProfile:
        pass


class LuminanceContrastAnalyzer(BaseContrastAnalyzer):
    def analyze(self, image: np.ndarray, landmarks: FacialLandmarkResult) -> ContrastProfile:
        h, w = image.shape[:2]
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image

        # 1. Skin luminance from cheek patch
        cx, cy = landmarks.get_pixel_coords(50)
        rad = max(4, int(min(w, h) * 0.02))
        skin_patch = gray[max(0, cy-rad):min(h, cy+rad), max(0, cx-rad):min(w, cx+rad)]
        skin_lum = float(np.mean(skin_patch)) if skin_patch.size > 0 else 140.0

        # 2. Eyebrow luminance
        bx, by = landmarks.get_pixel_coords(LandmarkIndices.LEFT_BROW[2])
        brow_patch = gray[max(0, by-rad):min(h, by+rad), max(0, bx-rad):min(w, bx+rad)]
        brow_lum = float(np.mean(brow_patch)) if brow_patch.size > 0 else 80.0

        # 3. Hair / Upper forehead region
        fx, fy = landmarks.get_pixel_coords(LandmarkIndices.FOREHEAD_TOP)
        hair_y = max(0, fy - rad*3)
        hair_patch = gray[hair_y:fy, max(0, fx-rad*3):min(w, fx+rad*3)]
        hair_lum = float(np.mean(hair_patch)) if hair_patch.size > 0 else brow_lum

        # Luminance Delta between skin and darker features
        delta_brow = abs(skin_lum - brow_lum)
        delta_hair = abs(skin_lum - hair_lum)
        max_delta = max(delta_brow, delta_hair)

        # Normalized contrast score 0.0 to 1.0
        contrast_score = min(1.0, max_delta / 120.0)

        if contrast_score < 0.35:
            level = "LOW"
            intensities = ["Subtle", "Soft", "Translucent"]
            palettes = ["Transparent", "Champagne", "Light Brown", "Soft Grey", "Subtle Gold"]
        elif contrast_score < 0.65:
            level = "MEDIUM"
            intensities = ["Balanced", "Warm", "Classic"]
            palettes = ["Medium Brown", "Classic Tortoise", "Gunmetal", "Amber", "Muted Black"]
        else:
            level = "HIGH"
            intensities = ["Bold", "Definitive", "Strong"]
            palettes = ["Deep Black", "Dark Tortoise", "Espresso", "Polished Metallic", "Bold Crimson"]

        return ContrastProfile(
            level=level,
            contrast_score=contrast_score,
            recommended_intensities=intensities,
            recommended_color_palettes=palettes
        )
