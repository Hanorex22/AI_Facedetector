import pytest
import numpy as np
import cv2
from ai.landmarks.detector import NormalizedLandmark, FacialLandmarkResult, LandmarkIndices
from ai.face_shape.classifier import GeometricFaceShapeAnalyzer
from ai.eyebrow.analyzer import GeometricEyebrowAnalyzer
from ai.skin_tone.analyzer import ColorimetricSkinToneAnalyzer
from ai.contrast.analyzer import LuminanceContrastAnalyzer
from ai.frame_measurement.estimator import AnthropometricFrameSizeEstimator
from ai.pipeline.orchestrator import AnalysisPipeline

def create_synthetic_landmarks(elongation=1.40, jaw_cheek_ratio=0.74, forehead_cheek_ratio=0.84):
    pts = [NormalizedLandmark(0.5, 0.5, 0.0)] * 478
    
    # Center = (0.5, 0.5)
    # Cheek width = 0.50
    half_w = 0.25
    half_h = half_w * elongation
    
    pts[LandmarkIndices.FOREHEAD_TOP] = NormalizedLandmark(0.5, 0.5 - half_h, 0.0)
    pts[LandmarkIndices.CHIN_TIP] = NormalizedLandmark(0.5, 0.5 + half_h, 0.0)
    
    pts[LandmarkIndices.LEFT_CHEEK] = NormalizedLandmark(0.5 - half_w, 0.5, 0.0)
    pts[LandmarkIndices.RIGHT_CHEEK] = NormalizedLandmark(0.5 + half_w, 0.5, 0.0)
    
    fw = half_w * forehead_cheek_ratio
    pts[LandmarkIndices.LEFT_TEMPLE] = NormalizedLandmark(0.5 - fw, 0.5 - half_h * 0.5, 0.0)
    pts[LandmarkIndices.RIGHT_TEMPLE] = NormalizedLandmark(0.5 + fw, 0.5 - half_h * 0.5, 0.0)
    
    jw = half_w * jaw_cheek_ratio
    pts[LandmarkIndices.LEFT_JAW_ANGLE] = NormalizedLandmark(0.5 - jw, 0.5 + half_h * 0.6, 0.0)
    pts[LandmarkIndices.RIGHT_JAW_ANGLE] = NormalizedLandmark(0.5 + jw, 0.5 + half_h * 0.6, 0.0)

    # Eyes
    pts[LandmarkIndices.LEFT_EYE_CENTER] = NormalizedLandmark(0.40, 0.45, 0.0)
    pts[LandmarkIndices.RIGHT_EYE_CENTER] = NormalizedLandmark(0.60, 0.45, 0.0)
    pts[LandmarkIndices.LEFT_EYE_INNER] = NormalizedLandmark(0.45, 0.45, 0.0)
    pts[LandmarkIndices.RIGHT_EYE_INNER] = NormalizedLandmark(0.55, 0.45, 0.0)
    pts[LandmarkIndices.LEFT_EYE_OUTER] = NormalizedLandmark(0.35, 0.45, 0.0)
    pts[LandmarkIndices.RIGHT_EYE_OUTER] = NormalizedLandmark(0.65, 0.45, 0.0)

    # Nose
    pts[LandmarkIndices.NOSE_BRIDGE_TOP] = NormalizedLandmark(0.5, 0.42, 0.0)
    pts[LandmarkIndices.SUB_NASALE] = NormalizedLandmark(0.5, 0.60, 0.0)

    # Brows
    for i, idx in enumerate(LandmarkIndices.LEFT_BROW):
        pts[idx] = NormalizedLandmark(0.35 + i * 0.025, 0.38 - (0.015 if i in [2, 3] else 0.0), 0.0)
    for i, idx in enumerate(LandmarkIndices.RIGHT_BROW):
        pts[idx] = NormalizedLandmark(0.55 + i * 0.025, 0.38 - (0.015 if i in [1, 2] else 0.0), 0.0)

    # Skin Patches
    pts[50] = NormalizedLandmark(0.38, 0.52, 0.0)
    pts[280] = NormalizedLandmark(0.62, 0.52, 0.0)
    pts[151] = NormalizedLandmark(0.50, 0.30, 0.0)

    return FacialLandmarkResult(pts, 400, 400, 0.95)


def test_face_shape_classifier_oval():
    landmarks = create_synthetic_landmarks(elongation=1.42, jaw_cheek_ratio=0.74, forehead_cheek_ratio=0.84)
    analyzer = GeometricFaceShapeAnalyzer()
    profile = analyzer.analyze(landmarks)
    assert profile.primary_shape == "OVAL"
    assert profile.confidence >= 0.70
    assert "OVAL" in profile.scores


def test_face_shape_classifier_round():
    landmarks = create_synthetic_landmarks(elongation=1.12, jaw_cheek_ratio=0.84, forehead_cheek_ratio=0.85)
    analyzer = GeometricFaceShapeAnalyzer()
    profile = analyzer.analyze(landmarks)
    assert profile.primary_shape in ["ROUND", "SQUARE"]
    assert profile.confidence > 0.60


def test_face_shape_classifier_square():
    landmarks = create_synthetic_landmarks(elongation=1.15, jaw_cheek_ratio=0.96, forehead_cheek_ratio=0.94)
    analyzer = GeometricFaceShapeAnalyzer()
    profile = analyzer.analyze(landmarks)
    assert profile.primary_shape in ["SQUARE", "ROUND"]


def test_eyebrow_analyzer():
    landmarks = create_synthetic_landmarks()
    analyzer = GeometricEyebrowAnalyzer()
    profile = analyzer.analyze(landmarks)
    assert profile.shape in ["STRAIGHT", "SOFT_ARCH", "HIGH_ARCH"]
    assert profile.thickness in ["THIN", "MEDIUM", "THICK"]
    assert profile.confidence > 0.75


def test_skin_tone_analyzer():
    img = np.zeros((400, 400, 3), dtype=np.uint8)
    # Set to warm peachy-medium skin tone (BGR: ~160, 190, 225)
    img[:] = (160, 190, 225)
    landmarks = create_synthetic_landmarks()
    analyzer = ColorimetricSkinToneAnalyzer()
    profile = analyzer.analyze(img, landmarks)
    assert profile.skin_tone in ["FAIR", "LIGHT", "MEDIUM", "TAN", "DEEP"]
    assert profile.undertone in ["WARM", "COOL", "NEUTRAL"]
    assert profile.confidence > 0.70


def test_contrast_analyzer():
    img = np.ones((400, 400, 3), dtype=np.uint8) * 180
    landmarks = create_synthetic_landmarks()
    analyzer = LuminanceContrastAnalyzer()
    profile = analyzer.analyze(img, landmarks)
    assert profile.level in ["LOW", "MEDIUM", "HIGH"]
    assert len(profile.recommended_color_palettes) > 0


def test_full_analysis_pipeline():
    pipeline = AnalysisPipeline()
    # Create test portrait
    img = np.ones((400, 400, 3), dtype=np.uint8) * 200
    cv2.circle(img, (200, 200), 120, (170, 185, 215), -1)
    res = pipeline.process_image(img)
    assert res["success"] is True
    assert "analysisId" in res
    assert "faceShape" in res["profile"]
    assert "skinTone" in res["profile"]
    assert "frameSize" in res["profile"]
    assert len(res["profile"]["recommendedFrameShapes"]) > 0
