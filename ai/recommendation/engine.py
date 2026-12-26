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
        frame_color = frame.get("color") or "Classic"
        frame_color_fam = frame.get("color_family") or frame_color
        frame_size = (frame.get("size") or "Medium").upper()
        frame_style = frame.get("style") or "Classic"
        frame_material = frame.get("material") or "Acetate"
        compatibility = frame.get("compatibility") or {}

        # 1. Face Shape Compatibility (0 - 100) — evaluated strictly from approved Frame Shape
        shape_rules = FACE_SHAPE_RULES.get(face_shape, FACE_SHAPE_RULES["OVAL"])

        def _score_shape_token(token: str) -> int:
            norm = token.lower().replace("-", " ")
            if any(p.lower().replace("-", " ") in norm for p in shape_rules["preferred"]):
                return 96
            if any(a.lower().replace("-", " ") in norm for a in shape_rules.get("acceptable", [])):
                return 84
            if any(av.lower().replace("-", " ") in norm for av in shape_rules.get("avoid", [])):
                return 58
            return 78

        score_shape = _score_shape_token(frame_shape)

        # 2. Facial Proportion & Landmark Alignment Compatibility (0 - 100)
        # Deep frames balance elongated faces; slim frames balance shorter faces
        elongation = profile.get("faceShape", {}).get("measurements", {}).get("elongationRatio", 1.35)
        eye_symmetry = profile.get("eye", {}).get("symmetryScore", 0.95)
        if elongation > 1.45:
            deep_match = any(s in frame_shape for s in ["Wayfarer", "Aviator", "Square", "Round", "Octagonal"])
            score_proportion = 94 if deep_match else 80
        elif elongation < 1.18:
            wide_match = any(s in frame_shape for s in ["Rectangle", "Geometric", "Hexagonal", "Wayfarer", "Browline", "Cat-Eye", "Cat Eye"])
            score_proportion = 94 if wide_match else 78
        else:
            score_proportion = 92

        # Factor in actual frame dimensions, visual proportions, and multi-view cues when available
        dims = compatibility.get("dimensions") if isinstance(compatibility, dict) else None
        vis_props = compatibility.get("visualProportions") if isinstance(compatibility, dict) else None
        est_lens_width_str = str(profile.get("frameSize", {}).get("estimatedLensWidth", ""))
        est_bridge_str = str(profile.get("frameSize", {}).get("estimatedBridgeWidth", ""))
        eye_spacing = profile.get("eye", {}).get("spacingCategory", "BALANCED").upper()
        multi_view = profile.get("multiView", {})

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
        if isinstance(dims, dict) and dims.get("bridgeWidthMm") and est_bridge_str:
            try:
                target_b = float(est_bridge_str.replace("mm", "").split("-")[0].strip())
                if abs(float(dims["bridgeWidthMm"]) - target_b) <= 1.5:
                    score_proportion = min(100, score_proportion + 2)
            except (ValueError, TypeError):
                pass
        if isinstance(dims, dict) and dims.get("templeLengthMm") and multi_view.get("templeReachCategory"):
            try:
                t_len = float(dims["templeLengthMm"])
                t_cat = multi_view["templeReachCategory"]
                if (t_cat == "Long" and t_len >= 145) or (t_cat == "Short" and t_len <= 140) or (t_cat == "Standard" and 138 <= t_len <= 146):
                    score_proportion = min(100, score_proportion + 2)
            except (ValueError, TypeError):
                pass

        # Use AI-extracted visual proportions (image-based ratio) if physical mm dims are absent
        if isinstance(vis_props, dict) and vis_props.get("frameAspectRatio"):
            try:
                frame_ar = float(vis_props["frameAspectRatio"])
                if elongation > 1.45 and frame_ar < 2.6:
                    score_proportion = min(100, score_proportion + 2)
                elif elongation < 1.18 and frame_ar >= 2.6:
                    score_proportion = min(100, score_proportion + 2)
            except (ValueError, TypeError):
                pass

        # Eye spacing vs rim/bridge alignment
        rim_type = (compatibility.get("rimType") if isinstance(compatibility, dict) else None) or ""
        if eye_spacing == "CLOSE_SET" and ("Rimless" in frame_shape or "Rimless" in rim_type or "Oval" in frame_shape):
            score_proportion = min(100, score_proportion + 2)
        elif eye_spacing == "WIDE_SET" and ("Wayfarer" in frame_shape or "Square" in frame_shape or "Browline" in frame_shape):
            score_proportion = min(100, score_proportion + 2)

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
        color_desc = frame_color.lower() if frame_color and frame_color.lower() != "unknown" else "balanced"
        explanation = (
            f"Your {face_shape.lower()} face shape pairs well with this {frame_shape.lower()} frame design (image-based visual suitability estimate). "
            f"{shape_reason} In addition, the {color_desc} finish complements your {undertone.lower()} undertone and {contrast_level.lower()} facial contrast."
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
