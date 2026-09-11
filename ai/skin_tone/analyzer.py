from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import cv2
import math
from ..landmarks.detector import FacialLandmarkResult, LandmarkIndices

class SkinToneProfile:
    def __init__(
        self,
        skin_tone: str, # FAIR, LIGHT, MEDIUM, TAN, DEEP
        undertone: str, # WARM, COOL, NEUTRAL
        confidence: float,
        metrics: Dict[str, Any]
    ):
        self.skin_tone = skin_tone
        self.undertone = undertone
        self.confidence = confidence
        self.metrics = metrics

    def to_dict(self) -> Dict[str, Any]:
        return {
            "skinTone": self.skin_tone,
            "undertone": self.undertone,
            "confidence": round(self.confidence, 2),
            "purposeNotice": "Aesthetic frame color harmony only. No demographic or biometric profiling.",
            "metrics": self.metrics
        }


class BaseSkinToneAnalyzer(ABC):
    @abstractmethod
    def analyze(self, image: np.ndarray, landmarks: FacialLandmarkResult) -> SkinToneProfile:
        pass


class ColorimetricSkinToneAnalyzer(BaseSkinToneAnalyzer):
    """
    Samples isolated skin patches on cheeks and forehead, converting to CIELAB space
    to calculate Individual Typology Angle (ITA) and undertone balance.
    """
    def analyze(self, image: np.ndarray, landmarks: FacialLandmarkResult) -> SkinToneProfile:
        h, w = image.shape[:2]
        
        # Sample patches from both cheeks and forehead
        patch_centers = [
            landmarks.get_pixel_coords(50), # Left cheek center
            landmarks.get_pixel_coords(280), # Right cheek center
            landmarks.get_pixel_coords(151), # Forehead center
        ]

        patch_radius = max(4, int(min(w, h) * 0.025))
        sampled_pixels = []

        for cx, cy in patch_centers:
            x1 = max(0, cx - patch_radius)
            x2 = min(w, cx + patch_radius)
            y1 = max(0, cy - patch_radius)
            y2 = min(h, cy + patch_radius)
            if x2 > x1 and y2 > y1:
                patch = image[y1:y2, x1:x2]
                sampled_pixels.append(patch.reshape(-1, 3))

        if not sampled_pixels or len(sampled_pixels) == 0:
            # Fallback default
            return SkinToneProfile("MEDIUM", "NEUTRAL", 0.70, {"cielab": {"L": 65, "a": 12, "b": 15}})

        all_pixels = np.vstack(sampled_pixels) # BGR
        # Filter extreme highlights (glare) and shadows
        gray = cv2.cvtColor(all_pixels.reshape(-1, 1, 3), cv2.COLOR_BGR2GRAY).flatten()
        valid_mask = (gray > 30) & (gray < 235)
        if np.sum(valid_mask) > 10:
            filtered_bgr = all_pixels[valid_mask]
        else:
            filtered_bgr = all_pixels

        # Compute median BGR
        median_bgr = np.median(filtered_bgr, axis=0).astype(np.uint8)
        median_pixel = np.uint8([[median_bgr]])

        # Convert to CIELAB
        cielab = cv2.cvtColor(median_pixel, cv2.COLOR_BGR2LAB)[0][0]
        # OpenCV scales L to 0..255 (actual L* is 0..100)
        # a, b are offset by 128
        L_star = float(cielab[0]) * (100.0 / 255.0)
        a_star = float(cielab[1]) - 128.0
        b_star = float(cielab[2]) - 128.0

        # Individual Typology Angle (ITA)
        # ITA = (arctan((L* - 50) / b*)) * (180 / pi)
        b_safe = b_star if abs(b_star) > 0.001 else 0.001
        ita = math.atan((L_star - 50.0) / b_safe) * (180.0 / math.pi)

        # Skin tone classification via ITA and L*
        if L_star >= 72.0 or ita > 55.0:
            tone = "FAIR"
        elif L_star >= 62.0 or ita > 40.0:
            tone = "LIGHT"
        elif L_star >= 50.0 or ita > 25.0:
            tone = "MEDIUM"
        elif L_star >= 38.0 or ita > 10.0:
            tone = "TAN"
        else:
            tone = "DEEP"

        # Undertone estimation based on chromatic axes a* (red/green) and b* (yellow/blue)
        # Warm: yellow/golden dominant (b* > a* + 2.0)
        # Cool: pink/cool dominant (a* > b* or low b*)
        # Neutral: balanced
        if b_star > (a_star + 3.0) and b_star > 5.0:
            undertone = "WARM"
        elif a_star > (b_star + 1.0) or b_star < 3.0:
            undertone = "COOL"
        else:
            undertone = "NEUTRAL"

        metrics = {
            "cielab": {
                "L": round(L_star, 1),
                "a": round(a_star, 1),
                "b": round(b_star, 1)
            },
            "itaDegrees": round(ita, 1),
            "rgbHex": f"#{int(median_bgr[2]):02x}{int(median_bgr[1]):02x}{int(median_bgr[0]):02x}"
        }

        return SkinToneProfile(
            skin_tone=tone,
            undertone=undertone,
            confidence=0.86,
            metrics=metrics
        )
