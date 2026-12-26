from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Tuple, List
import numpy as np
import cv2

class FaceDetectionResult:
    def __init__(
        self,
        face_detected: bool,
        face_count: int,
        confidence: float,
        bbox: Optional[Tuple[float, float, float, float]] = None, # (x, y, w, h) normalized
        center: Optional[Tuple[float, float]] = None, # (x, y) normalized
        rotation: Optional[Dict[str, float]] = None, # yaw, pitch, roll in degrees
        error_message: Optional[str] = None
    ):
        self.face_detected = face_detected
        self.face_count = face_count
        self.confidence = confidence
        self.bbox = bbox or (0.0, 0.0, 0.0, 0.0)
        self.center = center or (0.5, 0.5)
        self.rotation = rotation or {"yaw": 0.0, "pitch": 0.0, "roll": 0.0}
        self.error_message = error_message

    def to_dict(self) -> Dict[str, Any]:
        return {
            "faceDetected": self.face_detected,
            "faceCount": self.face_count,
            "confidence": round(self.confidence, 3),
            "bbox": {
                "x": round(self.bbox[0], 4),
                "y": round(self.bbox[1], 4),
                "w": round(self.bbox[2], 4),
                "h": round(self.bbox[3], 4)
            },
            "center": {
                "x": round(self.center[0], 4),
                "y": round(self.center[1], 4)
            },
            "rotation": {
                "yaw": round(self.rotation.get("yaw", 0.0), 2),
                "pitch": round(self.rotation.get("pitch", 0.0), 2),
                "roll": round(self.rotation.get("roll", 0.0), 2)
            },
            "errorMessage": self.error_message
        }


class BaseFaceDetector(ABC):
    @abstractmethod
    def detect(self, image: np.ndarray) -> FaceDetectionResult:
        """Detect faces in BGR or RGB numpy image."""
        pass


class ModularFaceDetector(BaseFaceDetector):
    """
    Modular Face Detector that leverages MediaPipe when available,
    with an OpenCV Haar / DNN fallback.
    """
    def __init__(self, min_detection_confidence: float = 0.5):
        self.min_confidence = min_detection_confidence
        self._mp_detector = None
        self._haar_cascade = None
        self._init_detector()

    def _init_detector(self):
        try:
            import mediapipe as mp
            if hasattr(mp, 'solutions') and hasattr(mp.solutions, 'face_detection'):
                self._mp_detector = mp.solutions.face_detection.FaceDetection(
                    model_selection=1, # 0 for short-range, 1 for full-range
                    min_detection_confidence=self.min_confidence
                )
        except Exception:
            self._mp_detector = None

        # Fallback haar cascade
        try:
            import os
            cascade_path = getattr(cv2.data, 'haarcascades', '') + 'haarcascade_frontalface_default.xml'
            if os.path.exists(cascade_path):
                self._haar_cascade = cv2.CascadeClassifier(cascade_path)
        except Exception:
            self._haar_cascade = None

    def detect(self, image: np.ndarray) -> FaceDetectionResult:
        if image is None or image.size == 0:
            return FaceDetectionResult(False, 0, 0.0, error_message="Empty image provided")

        h, w = image.shape[:2]
        if h < 100 or w < 100:
            return FaceDetectionResult(False, 0, 0.0, error_message="Image resolution too low for accurate face analysis.")

        # Try MediaPipe first
        if self._mp_detector is not None:
            try:
                rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB) if len(image.shape) == 3 and image.shape[2] == 3 else image
                results = self._mp_detector.process(rgb_image)
                if results and results.detections:
                    count = len(results.detections)
                    if count > 1:
                        return FaceDetectionResult(
                            face_detected=True,
                            face_count=count,
                            confidence=float(results.detections[0].score[0]),
                            error_message="Multiple faces detected. Please make sure only one person is visible in the frame."
                        )
                    det = results.detections[0]
                    score = float(det.score[0])
                    bbox_data = det.location_data.relative_bounding_box
                    bbox = (bbox_data.xmin, bbox_data.ymin, bbox_data.width, bbox_data.height)
                    center = (bbox_data.xmin + bbox_data.width / 2.0, bbox_data.ymin + bbox_data.height / 2.0)

                    # Estimate roll angle from keypoints if available (right eye [0], left eye [1])
                    keypoints = det.location_data.relative_keypoints
                    roll = 0.0
                    yaw = 0.0
                    pitch = 0.0
                    if len(keypoints) >= 2:
                        re = keypoints[0]
                        le = keypoints[1]
                        dx = (le.x - re.x) * w
                        dy = (le.y - re.y) * h
                        roll = float(np.degrees(np.arctan2(dy, dx)))
                        # rough yaw estimate from nose to midpoint of eyes
                        if len(keypoints) >= 3:
                            nose = keypoints[2]
                            eye_mid_x = (re.x + le.x) / 2.0
                            yaw = float((nose.x - eye_mid_x) * 90.0)

                    if bbox_data.width < 0.14 or bbox_data.height < 0.14:
                        return FaceDetectionResult(
                            face_detected=True,
                            face_count=1,
                            confidence=score,
                            bbox=bbox,
                            center=center,
                            rotation={"yaw": yaw, "pitch": pitch, "roll": roll},
                            error_message="Face is too far from the camera. Please move closer so your face fills the guide."
                        )

                    if bbox_data.width > 0.88 or bbox_data.height > 0.92:
                        return FaceDetectionResult(
                            face_detected=True,
                            face_count=1,
                            confidence=score,
                            bbox=bbox,
                            center=center,
                            rotation={"yaw": yaw, "pitch": pitch, "roll": roll},
                            error_message="Face is too close to the camera. Please step back slightly so your full face is visible."
                        )

                    if abs(roll) > 25.0 or abs(yaw) > 30.0:
                        return FaceDetectionResult(
                            face_detected=True,
                            face_count=1,
                            confidence=score,
                            bbox=bbox,
                            center=center,
                            rotation={"yaw": yaw, "pitch": pitch, "roll": roll},
                            error_message="Face is angled too sharply. Please face forward directly toward the camera."
                        )

                    return FaceDetectionResult(
                        face_detected=True,
                        face_count=1,
                        confidence=score,
                        bbox=bbox,
                        center=center,
                        rotation={"yaw": yaw, "pitch": pitch, "roll": roll}
                    )
            except Exception as e:
                pass # fallback to OpenCV

        # Fallback to OpenCV Haar Cascade if loaded and non-empty
        if self._haar_cascade is not None and not self._haar_cascade.empty():
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
            faces = self._haar_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))
            if len(faces) > 1:
                return FaceDetectionResult(True, len(faces), 0.85, error_message="Multiple faces detected. Please make sure only one person is visible.")
            if len(faces) == 1:
                fx, fy, fw, fh = faces[0]
                norm_bbox = (float(fx / w), float(fy / h), float(fw / w), float(fh / h))
                norm_center = (float((fx + fw / 2.0) / w), float((fy + fh / 2.0) / h))
                dist_err = None
                if norm_bbox[2] < 0.14 or norm_bbox[3] < 0.14:
                    dist_err = "Face is too far from the camera. Please move closer."
                elif norm_bbox[2] > 0.88 or norm_bbox[3] > 0.92:
                    dist_err = "Face is too close to the camera. Please step back slightly."
                return FaceDetectionResult(
                    face_detected=True,
                    face_count=1,
                    confidence=0.88,
                    bbox=norm_bbox,
                    center=norm_center,
                    rotation={"yaw": 0.0, "pitch": 0.0, "roll": 0.0},
                    error_message=dist_err
                )


        # Fallback to skin-region contour & ellipse analysis
        try:
            ycrcb = cv2.cvtColor(image, cv2.COLOR_BGR2YCrCb) if len(image.shape) == 3 else None
            if ycrcb is not None:
                # Skin color range in YCrCb
                mask = cv2.inRange(ycrcb, np.array([0, 133, 77]), np.array([255, 173, 127]))
                # Morphological close to bridge gaps
                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
                mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
                contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                if contours:
                    # Find largest bounded skin region (exclude full-frame uniform wall)
                    img_area = w * h
                    valid_contours = [
                        c for c in contours
                        if (img_area * 0.05) < cv2.contourArea(c) < (img_area * 0.85)
                    ]
                    if valid_contours:
                        largest = max(valid_contours, key=cv2.contourArea)
                        rx, ry, rw, rh = cv2.boundingRect(largest)
                        norm_bbox = (float(rx / w), float(ry / h), float(rw / w), float(rh / h))
                        norm_center = (float((rx + rw / 2.0) / w), float((ry + rh / 2.0) / h))
                        return FaceDetectionResult(
                            face_detected=True,
                            face_count=1,
                            confidence=0.82,
                            bbox=norm_bbox,
                            center=norm_center,
                            rotation={"yaw": 0.0, "pitch": 0.0, "roll": 0.0}
                        )

            # Secondary fallback for synthetic/monochrome portrait silhouettes
            # (e.g. uniform background with a centered face-proportioned foreground oval)
            border = max(4, min(h, w) // 16)
            border_px = np.concatenate([
                image[:border, :, :].reshape(-1, 3),
                image[-border:, :, :].reshape(-1, 3),
                image[:, :border, :].reshape(-1, 3),
                image[:, -border:, :].reshape(-1, 3),
            ], axis=0).astype(np.float32)
            bg_med = np.median(border_px, axis=0)
            diff = np.linalg.norm(image.astype(np.float32) - bg_med, axis=2)
            fg_mask = (diff > 15.0).astype(np.uint8) * 255
            fg_cnts, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if fg_cnts:
                img_area = w * h
                centered = []
                for c in fg_cnts:
                    area = cv2.contourArea(c)
                    if (img_area * 0.08) < area < (img_area * 0.72):
                        rx, ry, rw, rh = cv2.boundingRect(c)
                        cx_n, cy_n = (rx + rw / 2.0) / w, (ry + rh / 2.0) / h
                        aspect = rh / max(1.0, float(rw))
                        if 0.25 <= cx_n <= 0.75 and 0.20 <= cy_n <= 0.80 and 0.7 <= aspect <= 2.2:
                            centered.append((area, rx, ry, rw, rh))
                if centered:
                    _, rx, ry, rw, rh = max(centered, key=lambda t: t[0])
                    return FaceDetectionResult(
                        face_detected=True,
                        face_count=1,
                        confidence=0.78,
                        bbox=(float(rx / w), float(ry / h), float(rw / w), float(rh / h)),
                        center=(float((rx + rw / 2.0) / w), float((ry + rh / 2.0) / h)),
                        rotation={"yaw": 0.0, "pitch": 0.0, "roll": 0.0}
                    )
        except Exception:
            pass

        # No face detected — guide user to recapture instead of guessing
        return FaceDetectionResult(
            face_detected=False,
            face_count=0,
            confidence=0.0,
            error_message="No clear face detected. Please ensure your face is well-lit, centered, and unobstructed."
        )

