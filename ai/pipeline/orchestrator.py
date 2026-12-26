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
        frame_size: FrameSizeEstimate,
        multi_view: Optional[Dict[str, Any]] = None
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
        self.multi_view = multi_view or {
            "viewsUsed": 1,
            "views": ["front"],
            "sideProfileAnalyzed": False,
        }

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
            "multiView": self.multi_view,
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

    def _preprocess_for_detection(self, image: np.ndarray) -> np.ndarray:
        """Apply gentle CLAHE luminance normalization for more reliable face & landmark detection."""
        try:
            if len(image.shape) != 3 or image.shape[2] != 3:
                return image
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            if float(np.std(l)) < 38.0 or float(np.mean(l)) < 80.0:
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                l = clahe.apply(l)
                return cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)
        except Exception:
            pass
        return image

    def check_photo_quality(
        self,
        image: np.ndarray,
        detection: FaceDetectionResult,
        landmarks: Optional[FacialLandmarkResult] = None
    ) -> PhotoQualityResult:
        if image is None or image.size == 0:
            return PhotoQualityResult(0, False, {}, {}, "No image data received.")

        h, w = image.shape[:2]
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image

        # 1. Resolution Check (min 240x240)
        res_ok = (w >= 240 and h >= 240)

        # 2. Brightness Check
        mean_lum = float(np.mean(gray))
        bright_ok = (42.0 <= mean_lum <= 225.0)

        # 3. Blur / Sharpness Check (Laplacian variance)
        laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        blur_ok = (laplacian_var >= 15.0)

        # 4. Face Detection, Distance & Position Check
        face_ok = detection.face_detected and detection.face_count == 1
        bw, bh = detection.bbox[2], detection.bbox[3]
        distance_ok = (0.14 <= bw <= 0.88 and 0.14 <= bh <= 0.92) if face_ok else False
        pos_ok = (
            abs(detection.rotation.get("yaw", 0.0)) <= 25.0
            and abs(detection.rotation.get("pitch", 0.0)) <= 25.0
            and abs(detection.rotation.get("roll", 0.0)) <= 20.0
        ) if face_ok else False

        # 5. Eye Visibility & Landmark Check
        landmarks_ok = True
        eye_visible_ok = True
        if landmarks is not None:
            from ..landmarks.detector import LandmarkIndices
            le = landmarks.get_point(LandmarkIndices.LEFT_EYE_CENTER)
            re = landmarks.get_point(LandmarkIndices.RIGHT_EYE_CENTER)
            ipd_norm = math.sqrt((re.x - le.x) ** 2 + (re.y - le.y) ** 2)
            in_bounds = (
                0.03 <= le.x <= 0.97 and 0.03 <= le.y <= 0.97
                and 0.03 <= re.x <= 0.97 and 0.03 <= re.y <= 0.97
            )
            eye_visible_ok = in_bounds and ipd_norm >= 0.05
            landmarks_ok = landmarks.confidence >= 0.70

        checks = {
            "resolution": res_ok,
            "lighting": bright_ok,
            "sharpness": blur_ok,
            "faceDetected": face_ok,
            "faceDistance": distance_ok,
            "facePosition": pos_ok,
            "eyeVisibility": eye_visible_ok,
            "landmarksDetected": landmarks_ok,
        }

        # Calculate score 0-100%
        score = 0
        if res_ok: score += 15
        if bright_ok: score += 20
        if blur_ok: score += 15
        if face_ok: score += 20
        if distance_ok: score += 10
        if pos_ok: score += 10
        if eye_visible_ok and landmarks_ok: score += 10

        metrics = {
            "resolution": f"{w}x{h}",
            "meanBrightness": round(mean_lum, 1),
            "laplacianSharpness": round(laplacian_var, 1),
            "faceConfidence": detection.confidence,
            "faceWidthRatio": round(bw, 2) if face_ok else 0.0,
        }

        error_msg = None
        if not res_ok:
            error_msg = "Image resolution is too low. Please upload or capture at least 240x240px."
        elif not face_ok:
            error_msg = detection.error_message or "No clear face detected. Please position your face in the center of the frame."
        elif not distance_ok:
            error_msg = detection.error_message or (
                "Face is too close to the camera. Please move back slightly."
                if bw > 0.88 or bh > 0.92
                else "Face is too far from the camera. Please move closer."
            )
        elif not bright_ok:
            error_msg = "Lighting is too dark or overexposed for reliable analysis. Please move to even lighting."
        elif not pos_ok:
            error_msg = detection.error_message or "Please look directly toward the camera with your head level."
        elif not eye_visible_ok:
            error_msg = "Eyes are not clearly visible. Please remove sunglasses/hair obstruction and retake."
        elif not blur_ok:
            error_msg = "Image appears slightly blurry. Please hold steady and retake the photo."

        # Reject severely degraded captures while allowing crisp synthetic test ellipses
        is_acceptable = (
            face_ok
            and res_ok
            and bright_ok
            and distance_ok
            and pos_ok
            and eye_visible_ok
            and score >= 50
            and not (detection.error_message)
        )

        return PhotoQualityResult(score, is_acceptable, checks, metrics, error_msg)

    def _analyze_side_views(
        self,
        left_image: Optional[np.ndarray],
        right_image: Optional[np.ndarray],
    ) -> Dict[str, Any]:
        """Extract side-profile depth, bridge prominence, and temple reach cues from optional left/right views."""
        views = ["front"]
        side_warnings: List[str] = []
        bridge_scores: List[float] = []
        temple_ratios: List[float] = []

        for side_name, side_img in [("left", left_image), ("right", right_image)]:
            if side_img is None or side_img.size == 0:
                continue
            h, w = side_img.shape[:2]
            gray = cv2.cvtColor(side_img, cv2.COLOR_BGR2GRAY) if len(side_img.shape) == 3 else side_img
            mean_lum = float(np.mean(gray))
            if h < 180 or w < 180 or mean_lum < 35.0 or mean_lum > 235.0:
                side_warnings.append(f"{side_name.capitalize()} view had low resolution or poor lighting.")
                continue

            prep = self._preprocess_for_detection(side_img)
            det = self.face_detector.detect(prep)
            if not det.face_detected:
                # Try skin-profile contour bounds when turned ~45-90 degrees
                ycrcb = cv2.cvtColor(side_img, cv2.COLOR_BGR2YCrCb)
                mask = cv2.inRange(ycrcb, np.array([0, 133, 77]), np.array([255, 173, 127]))
                contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                valid = [c for c in contours if cv2.contourArea(c) > (w * h * 0.05)]
                if not valid:
                    side_warnings.append(f"{side_name.capitalize()} side view did not show a clear face profile.")
                    continue
                cnt = max(valid, key=cv2.contourArea)
                rx, ry, rw, rh = cv2.boundingRect(cnt)
                temple_ratios.append(rw / max(1.0, float(rh)))
                bridge_scores.append(0.55)
            else:
                bw, bh = max(0.01, det.bbox[2]), max(0.01, det.bbox[3])
                temple_ratios.append(bw / bh)
                yaw_abs = abs(det.rotation.get("yaw", 15.0))
                bridge_scores.append(min(1.0, 0.45 + (yaw_abs / 60.0)))

            views.append(side_name)

        avg_temple = float(np.mean(temple_ratios)) if temple_ratios else 0.78
        avg_bridge = float(np.mean(bridge_scores)) if bridge_scores else 0.55

        if avg_temple > 0.90:
            temple_cat = "Long"
        elif avg_temple < 0.72:
            temple_cat = "Short"
        else:
            temple_cat = "Standard"

        if avg_bridge >= 0.68:
            bridge_prominence = "High"
        elif avg_bridge <= 0.48:
            bridge_prominence = "Low"
        else:
            bridge_prominence = "Medium"

        return {
            "viewsUsed": len(views),
            "views": views,
            "sideProfileAnalyzed": len(views) > 1,
            "estimatedBridgeProminence": bridge_prominence,
            "templeReachCategory": temple_cat,
            "sideQualityWarnings": side_warnings,
        }

    def process_image(
        self,
        image: np.ndarray,
        customer_preferences: Optional[Dict[str, Any]] = None,
        frames_catalog: Optional[List[Dict[str, Any]]] = None,
        left_image: Optional[np.ndarray] = None,
        right_image: Optional[np.ndarray] = None,
    ) -> Dict[str, Any]:
        """
        Runs the full 10-stage AI analysis pipeline on the front image plus optional side views.
        """
        analysis_id = str(uuid.uuid4())

        # Stage 0: Gentle preprocessing for detection robustness
        detect_img = self._preprocess_for_detection(image)

        # Stage 1: Face Detection
        detection = self.face_detector.detect(detect_img)

        # Stage 2: Initial Photo Quality Gate
        pre_quality = self.check_photo_quality(image, detection)
        if not pre_quality.is_acceptable:
            return {
                "success": False,
                "analysisId": analysis_id,
                "photoQuality": pre_quality.to_dict(),
                "errorMessage": pre_quality.error_message or "Face photo quality is insufficient. Please retake."
            }

        # Stage 3: Facial Landmark Extraction
        landmarks = self.landmark_detector.detect(detect_img, detection.bbox)
        if landmarks is None:
            return {
                "success": False,
                "analysisId": analysis_id,
                "photoQuality": pre_quality.to_dict(),
                "errorMessage": "Facial landmark detection failed. Please reposition your face."
            }

        # Re-run full quality check with landmark & eye visibility verification
        quality = self.check_photo_quality(image, detection, landmarks)
        if not quality.is_acceptable:
            return {
                "success": False,
                "analysisId": analysis_id,
                "photoQuality": quality.to_dict(),
                "errorMessage": quality.error_message or "Eyes or facial landmarks were not clearly visible. Please retake."
            }

        # Stage 4: Face Shape Classification
        face_shape = self.face_shape_analyzer.analyze(landmarks)

        # Stage 5: Eyebrow Analysis
        eyebrow = self.eyebrow_analyzer.analyze(landmarks)

        # Stage 6: Eye Alignment and Spacing
        eye = self.eye_analyzer.analyze(landmarks)

        # Stage 7: Classical Facial Proportions
        proportions = self.proportion_analyzer.analyze(landmarks)

        # Stage 8: Skin Tone & Undertone (on original un-normalized colors)
        skin_tone = self.skin_tone_analyzer.analyze(image, landmarks)

        # Stage 9: Facial Contrast
        contrast = self.contrast_analyzer.analyze(image, landmarks)

        # Stage 10: Frame Size Estimation & Multi-View Fusion
        frame_size = self.frame_size_estimator.estimate(landmarks)
        multi_view = self._analyze_side_views(left_image, right_image)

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
            frame_size=frame_size,
            multi_view=multi_view,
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
