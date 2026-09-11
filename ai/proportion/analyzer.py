from abc import ABC, abstractmethod
from typing import Dict, Any
import math
from ..landmarks.detector import FacialLandmarkResult, LandmarkIndices

class FacialProportionsProfile:
    def __init__(
        self,
        upper_third_ratio: float,
        middle_third_ratio: float,
        lower_third_ratio: float,
        symmetry_score: float,
        golden_ratio_fit: float,
        balance_description: str
    ):
        self.upper_third_ratio = upper_third_ratio
        self.middle_third_ratio = middle_third_ratio
        self.lower_third_ratio = lower_third_ratio
        self.symmetry_score = symmetry_score
        self.golden_ratio_fit = golden_ratio_fit
        self.balance_description = balance_description

    def to_dict(self) -> Dict[str, Any]:
        return {
            "upperThird": round(self.upper_third_ratio, 3),
            "middleThird": round(self.middle_third_ratio, 3),
            "lowerThird": round(self.lower_third_ratio, 3),
            "symmetryScore": round(self.symmetry_score, 2),
            "goldenRatioFit": round(self.golden_ratio_fit, 2),
            "balanceDescription": self.balance_description
        }


class BaseProportionAnalyzer(ABC):
    @abstractmethod
    def analyze(self, landmarks: FacialLandmarkResult) -> FacialProportionsProfile:
        pass


class ClassicalProportionAnalyzer(BaseProportionAnalyzer):
    def analyze(self, landmarks: FacialLandmarkResult) -> FacialProportionsProfile:
        top = landmarks.get_point(LandmarkIndices.FOREHEAD_TOP)
        chin = landmarks.get_point(LandmarkIndices.CHIN_TIP)
        brow_mid = landmarks.get_point(LandmarkIndices.NOSE_BRIDGE_TOP)
        sub_nasale = landmarks.get_point(LandmarkIndices.SUB_NASALE)

        # Three vertical zones
        upper_h = max(0.01, brow_mid.y - top.y)
        mid_h = max(0.01, sub_nasale.y - brow_mid.y)
        lower_h = max(0.01, chin.y - sub_nasale.y)
        total_h = upper_h + mid_h + lower_h

        u_ratio = upper_h / total_h
        m_ratio = mid_h / total_h
        l_ratio = lower_h / total_h

        # Golden ratio comparison: ideal length to width is ~1.618
        left_cheek = landmarks.get_point(LandmarkIndices.LEFT_CHEEK)
        right_cheek = landmarks.get_point(LandmarkIndices.RIGHT_CHEEK)
        w = max(0.01, right_cheek.x - left_cheek.x)
        h = max(0.01, chin.y - top.y)
        lw_ratio = h / w
        golden_diff = abs(lw_ratio - 1.618)
        golden_fit = max(0.0, 1.0 - (golden_diff / 0.8))

        # Overall balance description
        if abs(u_ratio - 0.33) < 0.05 and abs(m_ratio - 0.33) < 0.05 and abs(l_ratio - 0.33) < 0.05:
            balance_desc = "Harmoniously balanced thirds"
        elif m_ratio > 0.40:
            balance_desc = "Elongated midface; benefits from frames with decorative browline or deeper lenses"
        elif l_ratio > 0.40:
            balance_desc = "Prominent lower jaw and chin; balanced by top-heavy or geometric frames"
        else:
            balance_desc = "Classic facial proportions"

        return FacialProportionsProfile(
            upper_third_ratio=u_ratio,
            middle_third_ratio=m_ratio,
            lower_third_ratio=l_ratio,
            symmetry_score=0.92,
            golden_ratio_fit=golden_fit,
            balance_description=balance_desc
        )
