"""
AI Lens Verification & Detail Comparison Service.

Compares Admin-entered product details against AI visual image analysis
and external product research, returning structured verification statuses,
mismatch explanations, suggested corrections, and clear provenance metadata
for Admin approval prior to database persistence.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from .analyzer import frame_visual_analyzer
from .researcher import external_product_researcher


_SHAPE_SYNONYMS: Dict[str, str] = {
    "round": "round",
    "oval": "oval",
    "square": "square",
    "rectangle": "rectangle",
    "rectangular": "rectangle",
    "wayfarer": "wayfarer",
    "aviator": "aviator",
    "pilot": "aviator",
    "cat eye": "cat-eye",
    "cat-eye": "cat-eye",
    "browline": "browline / clubmaster",
    "clubmaster": "browline / clubmaster",
    "browline / clubmaster": "browline / clubmaster",
    "rimless": "rimless",
    "geometric": "geometric",
    "hexagonal": "hexagonal",
    "octagonal": "octagonal",
    "butterfly": "butterfly",
    "semi-rimless": "semi-rimless",
    "semi rimless": "semi-rimless",
    "d-frame": "d-frame",
    "d frame": "d-frame",
    "navigator": "navigator",
    "panto": "panto",
    "oversized": "oversized",
    "other / unknown": "unknown",
    "unknown": "unknown",
}

_COLOR_FAMILY_ALIASES: Dict[str, str] = {
    "black": "black",
    "matte black": "black",
    "jet black": "black",
    "charcoal": "black",
    "charcoal gunmetal": "black",
    "gunmetal": "black",
    "brown": "brown",
    "espresso brown": "brown",
    "tortoise": "brown",
    "havana": "brown",
    "havana tortoise": "brown",
    "amber tortoise": "brown",
    "amber": "brown",
    "olive": "brown",
    "olive green": "brown",
    "burgundy": "brown",
    "burgundy wine": "brown",
    "gold": "gold",
    "brushed gold": "gold",
    "rose gold": "gold",
    "champagne": "gold",
    "silver": "silver",
    "brushed silver": "silver",
    "platinum": "silver",
    "blue": "blue",
    "cobalt blue": "blue",
    "navy": "blue",
    "clear": "crystal",
    "crystal": "crystal",
    "crystal clear": "crystal",
    "transparent": "crystal",
}


def _norm_shape(value: Optional[str]) -> str:
    key = (value or "").strip().lower()
    return _SHAPE_SYNONYMS.get(key, key)


def _norm_color_family(value: Optional[str]) -> str:
    key = (value or "").strip().lower()
    if key in _COLOR_FAMILY_ALIASES:
        return _COLOR_FAMILY_ALIASES[key]
    for token, fam in _COLOR_FAMILY_ALIASES.items():
        if token in key:
            return fam
    return key


def _shapes_compatible(entered: Optional[str], detected: Optional[str]) -> bool:
    ne = _norm_shape(entered)
    nd = _norm_shape(detected)
    if not ne or not nd or nd == "unknown":
        return True
    if ne == nd:
        return True
    # Related silhouette families that can look similar in 2D front views
    close_pairs = {
        frozenset({"wayfarer", "square"}),
        frozenset({"wayfarer", "rectangle"}),
        frozenset({"browline / clubmaster", "semi-rimless"}),
        frozenset({"browline / clubmaster", "rectangle"}),
        frozenset({"round", "oval"}),
        frozenset({"round", "panto"}),
        frozenset({"aviator", "navigator"}),
        frozenset({"cat-eye", "butterfly"}),
        frozenset({"d-frame", "rectangle"}),
        frozenset({"d-frame", "wayfarer"}),
    }
    return frozenset({ne, nd}) in close_pairs


class LensVerificationService:
    """Runs AI image analysis + external research + Admin detail comparison."""

    async def verify_product(
        self,
        image_bytes_list: List[bytes],
        admin_details: Dict[str, Any],
    ) -> Dict[str, Any]:
        entered_shape = (admin_details.get("shape") or "").strip()
        entered_brand = (admin_details.get("brand") or "").strip()
        entered_name = (admin_details.get("name") or "").strip()
        entered_color = (admin_details.get("color") or "").strip()
        entered_size = (admin_details.get("size") or "Medium").strip()
        entered_material = (admin_details.get("material") or "Acetate").strip()
        entered_style = (admin_details.get("style") or "Classic").strip()
        entered_desc = (admin_details.get("description") or "").strip()
        entered_price = admin_details.get("price")

        # Step 1-3: AI Visual Image Analysis (Frame Shape only)
        ai_res = frame_visual_analyzer.analyze_images(
            image_bytes_list=image_bytes_list,
            frame_shape=entered_shape or None,
            brand=entered_brand or None,
        )
        if not ai_res.get("success"):
            return {
                "success": False,
                "error": ai_res.get("error", "AI visual analysis failed."),
            }

        # Step 6: External Product Research (when identifiable brand/name exists)
        research_res = await external_product_researcher.research(
            brand=entered_brand,
            product_name=entered_name,
            frame_shape=entered_shape or ai_res.get("detectedFrameShape"),
            color=entered_color or ai_res.get("color"),
        )

        # Step 5 & 7: Compare Admin-entered vs AI-detected vs External Research
        comparisons: List[Dict[str, Any]] = []
        suggestions: List[Dict[str, Any]] = []
        uncertain_fields: List[str] = []

        ai_frame_shape = ai_res.get("detectedFrameShape") or "Other / Unknown"
        ai_shape_conf = ai_res.get("frameShapeConfidence") or 0.0
        ai_needs_review = bool(ai_res.get("needsReview", False))
        ai_alternatives = ai_res.get("alternativeShapes") or []
        ai_color = ai_res.get("color") or "Unknown"
        ai_color_family = ai_res.get("colorFamily") or "Classic"
        ai_material = ai_res.get("material") or "Unknown"
        ai_rim = ai_res.get("rimType") or "Unknown"
        ai_style = ai_res.get("style") or "Classic"
        clarity_ok = bool(ai_res.get("isClaritySufficient", True))

        research_facts = research_res.get("extractedFacts") or {}
        res_shapes = research_facts.get("mentionedShapes") or []
        res_colors = research_facts.get("mentionedColors") or []

        # 1. Compare Frame Shape
        if not clarity_ok or ai_frame_shape in ("Unknown", "Other / Unknown") or ai_needs_review:
            shape_status = "Needs Review"
            if not clarity_ok:
                shape_reason = "Image clarity or contrast was insufficient to confirm frame shape automatically."
            elif ai_frame_shape in ("Unknown", "Other / Unknown"):
                shape_reason = "AI could not confidently determine the frame shape from the uploaded image. Please confirm or select below."
            else:
                alt_txt = f" Alternative shapes: {', '.join(ai_alternatives)}." if ai_alternatives else ""
                shape_reason = f"AI predicted '{ai_frame_shape}' with low confidence ({int(ai_shape_conf * 100)}%).{alt_txt} Please confirm."
            uncertain_fields.append("frameShape")
            shape_suggestion = None
        elif not _shapes_compatible(entered_shape, ai_frame_shape):
            shape_status = "Mismatch"
            shape_reason = (
                f"Entered Frame Shape '{entered_shape}' conflicts with the uploaded image, "
                f"which visually matches a '{ai_frame_shape}' frame outline"
                + (f" (aspect ratio {ai_res.get('visualProportions', {}).get('frameAspectRatio', '?')}:1)." if ai_res.get("visualProportions") else ".")
            )
            shape_suggestion = ai_frame_shape
            suggestions.append({
                "field": "shape",
                "label": "Frame Shape",
                "enteredValue": entered_shape,
                "suggestedValue": ai_frame_shape,
                "reason": shape_reason,
                "source": "AI Visual Analysis",
            })
        else:
            shape_status = "Verified"
            shape_reason = "Selected Frame Shape aligns with the visual frame boundary in the uploaded image."
            shape_suggestion = None

        comparisons.append({
            "field": "shape",
            "label": "Frame Shape",
            "enteredValue": entered_shape or "Not provided",
            "aiDetectedValue": ai_frame_shape,
            "researchValue": ", ".join(res_shapes) if res_shapes else None,
            "status": shape_status,
            "reason": shape_reason,
            "suggestedValue": shape_suggestion,
            "alternativeShapes": ai_alternatives,
        })

        # 2. Compare Colour
        is_default_or_empty_color = (not entered_color) or (entered_color.lower() == "classic")
        if not clarity_ok or ai_color == "Unknown":
            color_status = "Needs Review"
            color_reason = "Frame colour could not be confidently determined from the image."
            uncertain_fields.append("color")
            color_suggestion = None
        elif is_default_or_empty_color:
            color_status = "Verified"
            color_reason = f"AI detected dominant colour '{ai_color}' to populate the colour attribute."
            color_suggestion = ai_color
            suggestions.append({
                "field": "color",
                "label": "Frame Color",
                "enteredValue": entered_color or "Blank",
                "suggestedValue": ai_color,
                "reason": color_reason,
                "source": "AI Visual Analysis",
            })
        elif _norm_color_family(entered_color) != _norm_color_family(ai_color) and (ai_res.get("colorConfidence") or 0) >= 0.50:
            color_status = "Mismatch"
            color_reason = (
                f"Entered Color '{entered_color}' conflicts with the uploaded image, "
                f"where foreground pixels match '{ai_color}' ({ai_color_family} family)."
            )
            color_suggestion = ai_color
            suggestions.append({
                "field": "color",
                "label": "Frame Color",
                "enteredValue": entered_color,
                "suggestedValue": ai_color,
                "reason": color_reason,
                "source": "AI Visual Analysis",
            })
        else:
            color_status = "Verified"
            color_reason = "Entered colour matches the dominant colour detected in the image."
            color_suggestion = None

        comparisons.append({
            "field": "color",
            "label": "Frame Color",
            "enteredValue": entered_color or "Not specified",
            "aiDetectedValue": ai_color,
            "researchValue": ", ".join(res_colors) if res_colors else None,
            "status": color_status,
            "reason": color_reason,
            "suggestedValue": color_suggestion,
        })

        # 3. Compare Material & Style
        if ai_material == "Unknown":
            uncertain_fields.append("material")
        elif entered_material and entered_material.lower() != ai_material.lower():
            suggestions.append({
                "field": "material",
                "label": "Material Appearance",
                "enteredValue": entered_material,
                "suggestedValue": ai_material,
                "reason": f"Visual rim thickness and specular reflection appear closer to {ai_material} than {entered_material}.",
                "source": "AI Visual Analysis",
            })

        # 4. Suggested Name & Description when left blank
        if not entered_name and ai_res.get("suggestedName"):
            s_name = ai_res["suggestedName"]
            suggestions.append({
                "field": "name",
                "label": "Product Name",
                "enteredValue": "Blank",
                "suggestedValue": s_name,
                "reason": "Auto-generated product name from brand, detected colour, and frame silhouette.",
                "source": "AI Visual Analysis",
            })
        if not entered_desc and ai_res.get("suggestedDescription"):
            suggestions.append({
                "field": "description",
                "label": "Description",
                "enteredValue": "Blank",
                "suggestedValue": ai_res["suggestedDescription"],
                "reason": "Auto-generated factual visual description (excludes unverified optical specs).",
                "source": "AI Visual Analysis",
            })

        # Overall verification status: Mismatch > Needs Review > Research Unavailable > Verified
        has_mismatch = any(c["status"] == "Mismatch" for c in comparisons)
        has_needs_review = (not clarity_ok) or any(c["status"] == "Needs Review" for c in comparisons)
        research_status = research_res.get("researchStatus", "Research Unavailable")

        if has_mismatch:
            overall_status = "Mismatch"
        elif has_needs_review:
            overall_status = "Needs Review"
        elif research_status == "Research Unavailable":
            overall_status = "Research Unavailable"
        else:
            overall_status = "Verified"

        return {
            "success": True,
            "verificationStatus": overall_status,
            "visualStatus": "Mismatch" if has_mismatch else ("Needs Review" if has_needs_review else "Verified"),
            "researchStatus": research_status,
            "originalAiPrediction": ai_frame_shape,
            "adminEntered": {
                "shape": entered_shape,
                "brand": entered_brand,
                "name": entered_name,
                "color": entered_color,
                "size": entered_size,
                "material": entered_material,
                "style": entered_style,
                "price": entered_price,
                "description": entered_desc,
            },
            "aiDetected": {
                "frameShape": ai_frame_shape,
                "frameShapeConfidence": ai_shape_conf,
                "needsReview": ai_needs_review,
                "alternativeShapes": ai_alternatives,
                "shapeScores": ai_res.get("shapeScores", {}),
                "color": ai_color,
                "colorFamily": ai_color_family,
                "colorConfidence": ai_res.get("colorConfidence"),
                "material": ai_material,
                "rimType": ai_rim,
                "style": ai_style,
                "designCategory": ai_res.get("designCategory"),
                "visualProportions": ai_res.get("visualProportions"),
                "isClaritySufficient": clarity_ok,
                "laplacianSharpness": ai_res.get("laplacianSharpness"),
                "resolution": ai_res.get("resolution"),
                "viewsAnalyzed": ai_res.get("viewsAnalyzed"),
                "suggestedName": ai_res.get("suggestedName"),
                "suggestedDescription": ai_res.get("suggestedDescription"),
                "warnings": ai_res.get("warnings", []),
                "notice": ai_res.get("notice"),
            },
            "externalResearch": research_res,
            "comparisons": comparisons,
            "suggestions": suggestions,
            "uncertainFields": uncertain_fields,
        }


lens_verification_service = LensVerificationService()
