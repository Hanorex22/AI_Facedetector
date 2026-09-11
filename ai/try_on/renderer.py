"""
Virtual Try-On canvas engine backend module.
Handles landmark-based frame positioning calculations and snapshot processing.
"""

import cv2
import numpy as np
from typing import Dict, Any, Optional, Tuple


class VirtualTryOnEngine:
    """
    Backend component for virtual try-on assistance.
    Computes precise spectacle frame overlay parameters
    using MediaPipe face landmark data.
    """

    # Optical spectacle width = ~2.1x the inter-pupillary distance
    FRAME_WIDTH_EYE_RATIO = 2.15
    # Frame height is ~0.37x of frame width (standard spectacle aspect ratio)
    FRAME_HEIGHT_RATIO = 0.37

    def compute_overlay_params(
        self,
        image_width: int,
        image_height: int,
        landmarks: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Compute spectacle frame overlay parameters:
        - center_x, center_y: frame center in pixels
        - frame_width: recommended rendered frame width
        - angle_rad: tilt angle in radians
        - scale: size multiplier (default 1.0)

        Falls back to estimated face center if no landmarks provided.
        """
        if landmarks and landmarks.get("anchors"):
            return self._compute_from_landmarks(image_width, image_height, landmarks)
        return self._compute_estimated(image_width, image_height)

    def _compute_from_landmarks(
        self,
        w: int,
        h: int,
        landmarks: Dict[str, Any]
    ) -> Dict[str, Any]:
        anchors = landmarks.get("anchors", {})

        left_eye = anchors.get("leftEyeCenter")
        right_eye = anchors.get("rightEyeCenter")
        nose_bridge = anchors.get("noseBridgeTop") or anchors.get("noseBridgeMid")

        if not (left_eye and right_eye):
            return self._compute_estimated(w, h)

        lx, ly = left_eye["x"] * w, left_eye["y"] * h
        rx, ry = right_eye["x"] * w, right_eye["y"] * h

        # Eye center midpoint
        cx = (lx + rx) / 2.0
        cy = (ly + ry) / 2.0

        # Blend with nose bridge for vertical accuracy
        if nose_bridge:
            cy = (cy + nose_bridge["y"] * h) / 2.0

        # Interpupillary distance → frame width
        ipd = np.sqrt((rx - lx) ** 2 + (ry - ly) ** 2)
        frame_width = ipd * self.FRAME_WIDTH_EYE_RATIO
        frame_height = frame_width * self.FRAME_HEIGHT_RATIO

        # Head tilt angle
        angle_rad = float(np.arctan2(ry - ly, rx - lx))

        return {
            "center_x": cx,
            "center_y": cy,
            "frame_width": frame_width,
            "frame_height": frame_height,
            "angle_rad": angle_rad,
            "scale": 1.0,
            "method": "landmark_anchored"
        }

    def _compute_estimated(self, w: int, h: int) -> Dict[str, Any]:
        """
        Fallback: place frame at estimated eye-level
        (40-45% from top of image, horizontal center).
        """
        cx = w * 0.5
        cy = h * 0.43
        frame_width = w * 0.55
        frame_height = frame_width * self.FRAME_HEIGHT_RATIO

        return {
            "center_x": cx,
            "center_y": cy,
            "frame_width": frame_width,
            "frame_height": frame_height,
            "angle_rad": 0.0,
            "scale": 1.0,
            "method": "estimated_center"
        }

    def render_try_on_composite(
        self,
        face_image: np.ndarray,
        frame_svg_raster: np.ndarray,
        overlay_params: Dict[str, Any],
        manual_adjustments: Optional[Dict[str, float]] = None
    ) -> np.ndarray:
        """
        Renders the spectacle frame overlay onto the face image.
        Returns a composite BGR image.

        Args:
            face_image: BGR numpy array of face photo
            frame_svg_raster: BGRA numpy array of spectacle frame (with alpha)
            overlay_params: params from compute_overlay_params()
            manual_adjustments: dict with keys scale, offset_x, offset_y, rotation_deg
        """
        output = face_image.copy()
        h, w = output.shape[:2]

        cx = overlay_params["center_x"]
        cy = overlay_params["center_y"]
        fw = overlay_params["frame_width"]
        fh = overlay_params["frame_height"]
        angle_rad = overlay_params["angle_rad"]
        scale = overlay_params.get("scale", 1.0)

        if manual_adjustments:
            scale *= manual_adjustments.get("scale", 1.0)
            cx += manual_adjustments.get("offset_x", 0)
            cy += manual_adjustments.get("offset_y", 0)
            angle_rad += np.deg2rad(manual_adjustments.get("rotation_deg", 0.0))

        fw = int(fw * scale)
        fh = int(fh * scale)

        if fw <= 0 or fh <= 0:
            return output

        # Resize frame SVG raster to target dimensions
        frame_resized = cv2.resize(frame_svg_raster, (fw, fh), interpolation=cv2.INTER_LANCZOS4)

        # Rotate frame
        rot_matrix = cv2.getRotationMatrix2D((fw / 2, fh / 2), np.degrees(angle_rad), 1.0)
        frame_rotated = cv2.warpAffine(frame_resized, rot_matrix, (fw, fh),
                                       flags=cv2.INTER_LANCZOS4,
                                       borderMode=cv2.BORDER_CONSTANT,
                                       borderValue=(0, 0, 0, 0))

        # Compute bounding box to paste onto output
        x1 = int(cx - fw / 2)
        y1 = int(cy - fh / 2)
        x2 = x1 + fw
        y2 = y1 + fh

        # Clamp to image bounds
        img_x1 = max(0, x1)
        img_y1 = max(0, y1)
        img_x2 = min(w, x2)
        img_y2 = min(h, y2)
        frame_x1 = img_x1 - x1
        frame_y1 = img_y1 - y1
        frame_x2 = frame_x1 + (img_x2 - img_x1)
        frame_y2 = frame_y1 + (img_y2 - img_y1)

        if img_x2 <= img_x1 or img_y2 <= img_y1:
            return output

        # Alpha compositing
        if frame_rotated.shape[2] == 4:
            alpha = frame_rotated[frame_y1:frame_y2, frame_x1:frame_x2, 3:4].astype(float) / 255.0
            frame_rgb = frame_rotated[frame_y1:frame_y2, frame_x1:frame_x2, :3].astype(float)
            bg = output[img_y1:img_y2, img_x1:img_x2].astype(float)
            composited = frame_rgb * alpha + bg * (1.0 - alpha)
            output[img_y1:img_y2, img_x1:img_x2] = composited.astype(np.uint8)
        else:
            output[img_y1:img_y2, img_x1:img_x2] = frame_rotated[frame_y1:frame_y2, frame_x1:frame_x2, :3]

        return output

    def encode_composite_jpeg(self, composite: np.ndarray, quality: int = 90) -> bytes:
        """Encode composite image to JPEG bytes."""
        _, buf = cv2.imencode(".jpg", composite, [cv2.IMWRITE_JPEG_QUALITY, quality])
        return buf.tobytes()


# Module-level singleton
try_on_engine = VirtualTryOnEngine()
