import pytest
from ai.recommendation.engine import FrameRecommendationEngine
from ai.recommendation.knowledge_base import DEFAULT_RECOMMENDATION_WEIGHTS

def test_recommendation_scoring_oval_warm():
    engine = FrameRecommendationEngine()
    profile = {
        "faceShape": {
            "primaryShape": "OVAL",
            "measurements": {"elongationRatio": 1.40}
        },
        "eyebrow": {"shape": "SOFT_ARCH"},
        "skinTone": {"skinTone": "MEDIUM", "undertone": "WARM"},
        "contrast": {"level": "MEDIUM"},
        "frameSize": {"category": "MEDIUM"}
    }

    test_frame_1 = {
        "id": "F1",
        "name": "Classic Tortoise Wayfarer",
        "brand": "Ray-Ban",
        "shape": "Wayfarer",
        "color": "Havana Tortoise",
        "color_family": "Tortoise",
        "size": "MEDIUM",
        "style": "Classic",
        "material": "Acetate"
    }

    test_frame_2 = {
        "id": "F2",
        "name": "Narrow Rectangle",
        "brand": "Generic",
        "shape": "Narrow Rectangle",
        "color": "Ice Blue",
        "color_family": "Blue",
        "size": "LARGE",
        "style": "Modern",
        "material": "Metal"
    }

    rec1 = engine.score_frame(test_frame_1, profile)
    rec2 = engine.score_frame(test_frame_2, profile)

    # Frame 1 (Wayfarer in Tortoise, Medium size) should score significantly higher than Frame 2
    assert rec1.match_score > rec2.match_score
    assert rec1.match_score >= 88
    assert "faceShape" in rec1.breakdown
    assert "proportion" in rec1.breakdown
    assert "size" in rec1.breakdown
    assert len(rec1.explanation) > 20
    assert "oval" in rec1.explanation.lower()


def test_customer_preferences_boost():
    engine = FrameRecommendationEngine()
    profile = {
        "faceShape": {"primaryShape": "ROUND", "measurements": {"elongationRatio": 1.12}},
        "eyebrow": {"shape": "STRAIGHT"},
        "skinTone": {"skinTone": "LIGHT", "undertone": "COOL"},
        "contrast": {"level": "HIGH"},
        "frameSize": {"category": "MEDIUM"}
    }

    frame = {
        "id": "F3",
        "name": "Architectural Black Square",
        "brand": "Tom Ford",
        "shape": "Square",
        "color": "Jet Black",
        "color_family": "Black",
        "size": "MEDIUM",
        "style": "Modern",
        "material": "Acetate"
    }

    rec_no_pref = engine.score_frame(frame, profile)
    rec_with_pref = engine.score_frame(frame, profile, customer_preferences={"style": "Modern", "color": "Dark"})

    # Matching preferences should increase style subscore
    assert rec_with_pref.breakdown["style"] >= rec_no_pref.breakdown["style"]
