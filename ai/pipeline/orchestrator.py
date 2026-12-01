import cv2
import numpy as np
import uuid
import math
from typing import Dict, Any, Optional, Tuple, List

from ..face_detection.detector import ModularFaceDetector, FaceDetectionResult
from ..landmarks.detector import ModularLandmarkDetector, FacialLandmarkResult
from ..face_shape.classifier import GeometricFaceShapeAnalyzer, FaceShapeProfile
from ..eyebrow.analyzer import GeometricEyebrowAnalyzer, EyebrowProfile
from ..eye.analyzer import GeometricEyeAnalyzer, EyeProfile
from ..proportion.analyzer import ClassicalProportionAnalyzer, FacialProportionsProfile
from ..skin_tone.analyzer import ColorimetricSkinToneAnalyzer, SkinToneProfile
from ..contrast.analyzer import LuminanceContrastAnalyzer, ContrastProfile
from ..frame_measurement.estimator import AnthropometricFrameSizeEstimator, FrameSizeEstimate
from ..recommendation.engine import FrameRecommendationEngine

class PhotoQualityResult:
    def __init__(
        self,
        overall_score: int,
        is_acceptable: bool,
        checks: Dict[str, bool],
        metrics: Dict[str, Any],
        error_message: Optional[str] = None
    ):
        self.overall_score = overall_score
        self.is_acceptable = is_acceptable
        self.checks = checks
        self.metrics = metrics
        self.error_message = error_message

    def to_dict(self) -> Dict[str, Any]:
        return {
            "overallScore": self.overall_score,
            "isAcceptable": self.is_acceptable,
            "checks": self.checks,
            "metrics": self.metrics,
            "errorMessage": self.error_message
        }


class CustomerAppearanceProfile:
    def __init__(
        self,
        analysis_id: str,
        quality: PhotoQualityResult,
        detection: FaceDetectionResult,
        landmarks: FacialLandmarkResult,
        face_shape: FaceShapeProfile,
        eyebrow: EyebrowProfile,
        eye: EyeProfile,
        proportions: FacialProportionsProfile,
        skin_tone: SkinToneProfile,
        contrast: ContrastProfile,
        frame_size: FrameSizeEstimate
    ):
        self.analysis_id = analysis_id
        self.quality = quality
        self.detection = detection
        self.landmarks = landmarks
        self.face_shape = face_shape
        self.eyebrow = eyebrow
        self.eye = eye
        self.proportions = proportions
        self.skin_tone = skin_tone
        self.contrast = contrast
        self.frame_size = frame_size

    def to_dict(self) -> Dict[str, Any]:
        return {
            "analysisId": self.analysis_id,
            "photoQuality": self.quality.to_dict(),
            "faceDetection": self.detection.to_dict(),
            "facialLandmarks": self.landmarks.to_dict(),
            "faceShape": self.face_shape.to_dict(),
            "eyebrow": self.eyebrow.to_dict(),
            "eye": self.eye.to_dict(),
            "facialProportions": self.proportions.to_dict(),
            "skinTone": self.skin_tone.to_dict(),
            "contrast": self.contrast.to_dict(),
            "frameSize": self.frame_size.to_dict(),
            "recommendedFrameShapes": self.get_recommended_shapes(),
            "recommendedColors": self.get_recommended_colors(),
            "disclaimer": "Style and aesthetic recommendations based on computer vision estimates. Not a clinical medical diagnosis or prescription measurement."
        }

    def get_recommended_shapes(self) -> List[str]:
        from ..recommendation.knowledge_base import FACE_SHAPE_RULES
        shape = self.face_shape.primary_shape.upper()
        rules = FACE_SHAPE_RULES.get(shape, FACE_SHAPE_RULES["OVAL"])
        return rules["preferred"]

    def get_recommended_colors(self) -> List[str]:
        from ..recommendation.knowledge_base import UNDERTONE_COLOR_RULES
        ut = self.skin_tone.undertone.upper()
        rules = UNDERTONE_COLOR_RULES.get(ut, UNDERTONE_COLOR_RULES["NEUTRAL"])
        return rules["preferred"]


class AnalysisPipeline:
    """
    Unified Computer Vision & AI analysis pipeline orchestrator.
    Modular design allowing each sub-analyzer to be replaced or fine-tuned.
    """
    def __init__(
        self,
        face_detector: Optional[ModularFaceDetector] = None,
        landmark_detector: Optional[ModularLandmarkDetector] = None,
        face_shape_analyzer: Optional[GeometricFaceShapeAnalyzer] = None,
        eyebrow_analyzer: Optional[GeometricEyebrowAnalyzer] = None,
        eye_analyzer: Optional[GeometricEyeAnalyzer] = None,
        proportion_analyzer: Optional[ClassicalProportionAnalyzer] = None,
        skin_tone_analyzer: Optional[ColorimetricSkinToneAnalyzer] = None,
        contrast_analyzer: Optional[LuminanceContrastAnalyzer] = None,
        frame_size_estimator: Optional[AnthropometricFrameSizeEstimator] = None,
        recommendation_engine: Optional[FrameRecommendationEngine] = None
    ):
        self.face_detector = face_detector or ModularFaceDetector()
        self.landmark_detector = landmark_detector or ModularLandmarkDetector()
        self.face_shape_analyzer = face_shape_analyzer or GeometricFaceShapeAnalyzer()
        self.eyebrow_analyzer = eyebrow_analyzer or GeometricEyebrowAnalyzer()
        self.eye_analyzer = eye_analyzer or GeometricEyeAnalyzer()
        self.proportion_analyzer = proportion_analyzer or ClassicalProportionAnalyzer()
        self.skin_tone_analyzer = skin_tone_analyzer or ColorimetricSkinToneAnalyzer()
        self.contrast_analyzer = contrast_analyzer or LuminanceContrastAnalyzer()
        self.frame_size_estimator = frame_size_estimator or AnthropometricFrameSizeEstimator()
        self.recommendation_engine = recommendation_engine or FrameRecommendationEngine()

    def check_photo_quality(self, image: np.ndarray, detection: FaceDetectionResult) -> PhotoQualityResult:
        if image is None or image.size == 0:
            return PhotoQualityResult(0, False, {}, {}, "No image data received.")

        h, w = image.shape[:2]
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image

        # 1. Resolution Check (min 240x240)
        res_ok = (w >= 240 and h >= 240)
        
        # 2. Brightness Check
        mean_lum = float(np.mean(gray))
        bright_ok = (45.0 <= mean_lum <= 220.0)

        # 3. Blur / Sharpness Check (Laplacian variance)
        laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        blur_ok = (laplacian_var >= 15.0)


        # 4. Face Detection & Position Check
        face_ok = detection.face_detected and detection.face_count == 1
        pos_ok = (abs(detection.rotation.get("yaw", 0.0)) <= 25.0 and
                  abs(detection.rotation.get("pitch", 0.0)) <= 25.0 and
                  abs(detection.rotation.get("roll", 0.0)) <= 20.0)

        checks = {
            "resolution": res_ok,
            "lighting": bright_ok,
            "sharpness": blur_ok,
            "faceDetected": face_ok,
            "facePosition": pos_ok
        }

        # Calculate score 0-100%
        score = 0
        if res_ok: score += 20
        if bright_ok: score += 25
        if blur_ok: score += 20
        if face_ok: score += 25
        if pos_ok: score += 10

        metrics = {
            "resolution": f"{w}x{h}",
            "meanBrightness": round(mean_lum, 1),
            "laplacianSharpness": round(laplacian_var, 1),
            "faceConfidence": detection.confidence
        }

        error_msg = None
        if not face_ok:
            error_msg = detection.error_message or "No face detected. Please position your face clearly in the camera frame."
        elif not bright_ok:
            error_msg = "The lighting is too low or overexposed for reliable analysis. Please use even lighting."
        elif not blur_ok:
            error_msg = "Image appears slightly blurry. Please hold steady and retake the photo."
        elif not pos_ok:
            error_msg = "Please face directly toward the camera for accurate frame fit."

        is_acceptable = (detection.face_detected and score >= 45)


        return PhotoQualityResult(score, is_acceptable, checks, metrics, error_msg)

    def process_image(
        self,
        image: np.ndarray,
        customer_preferences: Optional[Dict[str, Any]] = None,
        frames_catalog: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Runs the full 10-stage AI analysis pipeline on the given image.
        """
        analysis_id = str(uuid.uuid4())

        # Stage 1: Face Detection
        detection = self.face_detector.detect(image)

        # Stage 2: Photo Quality Check
        quality = self.check_photo_quality(image, detection)
        if not quality.is_acceptable and not detection.face_detected:
            return {
                "success": False,
                "analysisId": analysis_id,
                "photoQuality": quality.to_dict(),
                "errorMessage": quality.error_message or "Face could not be verified."
            }

        # Stage 3: Facial Landmark Extraction
        landmarks = self.landmark_detector.detect(image, detection.bbox)
        if landmarks is None:
            return {
                "success": False,
                "analysisId": analysis_id,
                "photoQuality": quality.to_dict(),
                "errorMessage": "Facial landmark detection failed. Please reposition your face."
            }

        # Stage 4: Face Shape Classification
        face_shape = self.face_shape_analyzer.analyze(landmarks)

        # Stage 5: Eyebrow Analysis
        eyebrow = self.eyebrow_analyzer.analyze(landmarks)

        # Stage 6: Eye Alignment and Spacing
        eye = self.eye_analyzer.analyze(landmarks)

        # Stage 7: Classical Facial Proportions
        proportions = self.proportion_analyzer.analyze(landmarks)

        # Stage 8: Skin Tone & Undertone
        skin_tone = self.skin_tone_analyzer.analyze(image, landmarks)

        # Stage 9: Facial Contrast
        contrast = self.contrast_analyzer.analyze(image, landmarks)

        # Stage 10: Frame Size Estimation
        frame_size = self.frame_size_estimator.estimate(landmarks)

        # Assemble Appearance Profile
        profile = CustomerAppearanceProfile(
            analysis_id=analysis_id,
            quality=quality,
            detection=detection,
            landmarks=landmarks,
            face_shape=face_shape,
            eyebrow=eyebrow,
            eye=eye,
            proportions=proportions,
            skin_tone=skin_tone,
            contrast=contrast,
            frame_size=frame_size
        )

        profile_dict = profile.to_dict()

        # Recommendation Generation
        recommendations = []
        if frames_catalog and len(frames_catalog) > 0:
            recommendations = self.recommendation_engine.rank_frames(
                frames=frames_catalog,
                profile=profile_dict,
                customer_preferences=customer_preferences,
                top_k=12
            )

        return {
            "success": True,
            "analysisId": analysis_id,
            "profile": profile_dict,
            "topRecommendations": recommendations
        }
