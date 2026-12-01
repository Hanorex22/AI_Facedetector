from typing import Dict, List, Any, Optional
from .knowledge_base import DEFAULT_RECOMMENDATION_WEIGHTS, FACE_SHAPE_RULES, UNDERTONE_COLOR_RULES, EYEBROW_RULES

class FrameRecommendation:
    def __init__(
        self,
        frame_id: str,
        frame_name: str,
        brand: str,
        match_score: int,
        breakdown: Dict[str, int],
        explanation: str,
        details: Optional[Dict[str, Any]] = None
    ):
        self.frame_id = frame_id
        self.frame_name = frame_name
        self.brand = brand
        self.match_score = match_score
        self.breakdown = breakdown
        self.explanation = explanation
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "frameId": self.frame_id,
            "frameName": self.frame_name,
            "brand": self.brand,
            "matchScore": self.match_score,
            "breakdown": self.breakdown,
            "explanation": self.explanation,
            **self.details
        }


class FrameRecommendationEngine:
    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.weights = weights or DEFAULT_RECOMMENDATION_WEIGHTS

    def score_frame(
        self,
        frame: Dict[str, Any],
        profile: Dict[str, Any],
        customer_preferences: Optional[Dict[str, Any]] = None
    ) -> FrameRecommendation:
        prefs = customer_preferences or {}
        face_shape = profile.get("faceShape", {}).get("primaryShape", "OVAL").upper()
        eyebrow_shape = profile.get("eyebrow", {}).get("shape", "SOFT_ARCH").upper()
        skin_tone = profile.get("skinTone", {}).get("skinTone", "MEDIUM").upper()
        undertone = profile.get("skinTone", {}).get("undertone", "WARM").upper()
        contrast_level = profile.get("contrast", {}).get("level", "MEDIUM").upper()
        recommended_size = profile.get("frameSize", {}).get("category", "MEDIUM").upper()

        frame_shape = frame.get("shape", "Rectangle")
        lens_shape = frame.get("lens_shape") or frame_shape
        frame_color = frame.get("color") or "Classic"
        frame_color_fam = frame.get("color_family") or frame_color
        frame_size = (frame.get("size") or "Medium").upper()
        frame_style = frame.get("style") or "Classic"
        frame_material = frame.get("material") or "Acetate"
        compatibility = frame.get("compatibility") or {}

        # 1. Face Shape Compatibility (0 - 100) — evaluates both frame shape and lens shape
        shape_rules = FACE_SHAPE_RULES.get(face_shape, FACE_SHAPE_RULES["OVAL"])

        def _score_shape_token(token: str) -> int:
            if any(p.lower() in token.lower() for p in shape_rules["preferred"]):
                return 96
            if any(a.lower() in token.lower() for a in shape_rules.get("acceptable", [])):
                return 84
            if any(av.lower() in token.lower() for av in shape_rules.get("avoid", [])):
                return 58
            return 78

        frame_shape_score = _score_shape_token(frame_shape)
        if lens_shape.lower() != frame_shape.lower():
            lens_shape_score = _score_shape_token(lens_shape)
            score_shape = int(round(0.6 * frame_shape_score + 0.4 * lens_shape_score))
        else:
            score_shape = frame_shape_score

        # 2. Facial Proportion & Landmark Alignment Compatibility (0 - 100)
        # Deep frames/lenses balance elongated faces; slim frames balance shorter faces
        elongation = profile.get("faceShape", {}).get("measurements", {}).get("elongationRatio", 1.35)
        eye_symmetry = profile.get("eye", {}).get("symmetryScore", 0.95)
        if elongation > 1.45:
            # Long face -> needs deeper frame/lens (Wayfarer, Aviator, Square, Round)
            deep_match = any(s in frame_shape or s in lens_shape for s in ["Wayfarer", "Aviator", "Square", "Round"])
            score_proportion = 94 if deep_match else 80
        elif elongation < 1.18:
            # Short / round face -> needs wider, narrower frame/lens (Rectangle, Geometric, Wayfarer)
            wide_match = any(s in frame_shape or s in lens_shape for s in ["Rectangle", "Geometric", "Wayfarer", "Browline"])
            score_proportion = 94 if wide_match else 78
        else:
            score_proportion = 92

        # Factor in actual frame dimensions if provided in compatibility metadata
        dims = compatibility.get("dimensions") if isinstance(compatibility, dict) else None
        est_lens_width_str = str(profile.get("frameSize", {}).get("estimatedLensWidth", ""))
        if isinstance(dims, dict) and dims.get("lensWidthMm") and est_lens_width_str:
            try:
                target_w = float(est_lens_width_str.replace("mm", "").split("-")[0].strip())
                diff_mm = abs(float(dims["lensWidthMm"]) - target_w)
                if diff_mm <= 2.0:
                    score_proportion = min(100, score_proportion + 3)
                elif diff_mm > 6.0:
                    score_proportion = max(60, score_proportion - 6)
            except (ValueError, TypeError):
                pass
        if eye_symmetry >= 0.92:
            score_proportion = min(100, score_proportion + 1)

        # 3. Frame Size Compatibility (0 - 100)
        if frame_size == recommended_size:
            score_size = 96
        elif (frame_size == "MEDIUM" and recommended_size in ["SMALL", "LARGE"]) or \
             (recommended_size == "MEDIUM" and frame_size in ["SMALL", "LARGE"]):
            score_size = 82
        else:
            score_size = 65

        # 4. Eyebrow Compatibility (0 - 100)
        brow_rule = EYEBROW_RULES.get(eyebrow_shape, EYEBROW_RULES["SOFT_ARCH"])
        if any(pt.lower() in frame_shape.lower() for pt in brow_rule["preferred_tops"]):
            score_eyebrow = 92
        else:
            score_eyebrow = 80

        # 5. Skin Tone & Undertone Compatibility (0 - 100)
        ut_rule = UNDERTONE_COLOR_RULES.get(undertone, UNDERTONE_COLOR_RULES["NEUTRAL"])
        if any(pc.lower() in frame_color.lower() or pc.lower() in frame_color_fam.lower() for pc in ut_rule["preferred"]):
            score_tone = 95
        elif any(ac.lower() in frame_color.lower() for ac in ut_rule.get("avoid", [])):
            score_tone = 65
        else:
            score_tone = 82

        # 6. Color Contrast Compatibility (0 - 100)
        score_contrast = 88
        if contrast_level == "LOW":
            if any(c in frame_color.lower() for c in ["clear", "transparent", "champagne", "grey", "gold", "light"]):
                score_contrast = 95
            elif "black" in frame_color.lower():
                score_contrast = 70
        elif contrast_level == "HIGH":
            if any(c in frame_color.lower() for c in ["black", "dark", "deep", "gunmetal", "tortoise"]):
                score_contrast = 96
            elif "clear" in frame_color.lower():
                score_contrast = 74
        else: # MEDIUM
            score_contrast = 92

        # 7. Style Preference Compatibility (0 - 100)
        pref_style = prefs.get("style")
        pref_color = prefs.get("color")
        pref_budget = prefs.get("budget")
        score_style = 85

        if pref_style and pref_style.lower() in frame_style.lower():
            score_style += 10
        if pref_color and pref_color != "Any":
            if pref_color.lower() in frame_color.lower() or pref_color.lower() in frame_color_fam.lower():
                score_style += 5

        score_style = min(100, score_style)

        # Weighted Total
        w = self.weights
        total_score = (
            score_shape * w.get("faceShape", 0.30) +
            score_proportion * w.get("proportion", 0.20) +
            score_size * w.get("size", 0.15) +
            score_eyebrow * w.get("eyebrow", 0.10) +
            score_tone * w.get("skinTone", 0.10) +
            score_contrast * w.get("contrast", 0.10) +
            score_style * w.get("style", 0.05)
        )

        match_score = int(round(total_score))

        breakdown = {
            "faceShape": score_shape,
            "proportion": score_proportion,
            "size": score_size,
            "eyebrow": score_eyebrow,
            "skinTone": score_tone,
            "contrast": score_contrast,
            "style": score_style
        }

        # Deterministic natural explanation (estimated visual suitability)
        shape_reason = shape_rules.get("reasoning", "")
        lens_note = (
            f" with a {lens_shape.lower()} lens profile"
            if lens_shape.lower() != frame_shape.lower()
            else ""
        )
        explanation = (
            f"Your {face_shape.lower()} face shape pairs well with this {frame_shape.lower()} design{lens_note} (estimated visual suitability). "
            f"{shape_reason} In addition, the {frame_color.lower()} finish complements your {undertone.lower()} undertone and {contrast_level.lower()} facial contrast."
        )

        return FrameRecommendation(
            frame_id=str(frame.get("id")),
            frame_name=frame.get("name", "Spectacle Frame"),
            brand=frame.get("brand", "Artisan Eyewear"),
            match_score=match_score,
            breakdown=breakdown,
            explanation=explanation,
            details=frame
        )

    def rank_frames(
        self,
        frames: List[Dict[str, Any]],
        profile: Dict[str, Any],
        customer_preferences: Optional[Dict[str, Any]] = None,
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        scored = [
            self.score_frame(f, profile, customer_preferences)
            for f in frames
        ]
        # Sort by matchScore descending
        scored.sort(key=lambda r: r.match_score, reverse=True)
        return [r.to_dict() for r in scored[:top_k]]
