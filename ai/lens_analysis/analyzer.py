"""
Computer-Vision Spectacle Frame Shape & Visual Attribute Analyzer.

Extracts observable visual characteristics from 1-3 product images
(primary front image plus optional additional views of the same product):
  - Overall Frame Shape (12 categories):
      Round, Oval, Rectangle, Square, Geometric, Cat-Eye, Aviator,
      Browline, Wayfarer, Hexagonal, Octagonal, Other / Unknown
  - Dominant frame colour & colour family
  - Material appearance (Acetate, Metal, Titanium, Unknown)
  - Rim type (Full-Rim, Semi-Rimless, Rimless, Unknown)
  - Design style & category
  - Image-based visual proportions (explicitly marked as visual estimates)
  - Factual name and description (never fabricating optical power/UV specs)

Uses preprocessing, boundary/eye-rim contour extraction, ellipse-fit residual,
perimeter turning-angle smoothness, polygonal corner analysis, symmetry,
taper, outer-corner upsweep, and browline density analysis so smooth curved
Round frames are never misclassified as Geometric/Polygonal.
"""

from __future__ import annotations

import io
import os
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

import cv2
import joblib
import numpy as np
from PIL import Image, ImageOps


SUPPORTED_FRAME_SHAPES: Tuple[str, ...] = (
    "Round",
    "Oval",
    "Rectangle",
    "Square",
    "Geometric",
    "Cat-Eye",
    "Aviator",
    "Browline / Clubmaster",
    "Wayfarer",
    "Hexagonal",
    "Octagonal",
    "Butterfly",
    "Rimless",
    "Semi-Rimless",
    "D-Frame",
    "Navigator",
    "Panto",
    "Oversized",
    "Other / Unknown",
)

_COLOR_PALETTE_LAB: List[Tuple[str, str, Tuple[int, int, int]]] = [
    ("Matte Black", "Black", (28, 28, 30)),
    ("Charcoal Gunmetal", "Black", (68, 72, 78)),
    ("Espresso Brown", "Brown", (72, 46, 32)),
    ("Havana Tortoise", "Tortoise", (128, 72, 34)),
    ("Amber Tortoise", "Tortoise", (175, 108, 44)),
    ("Brushed Gold", "Gold", (196, 160, 74)),
    ("Rose Gold", "Gold", (188, 134, 126)),
    ("Brushed Silver", "Silver", (190, 195, 202)),
    ("Cobalt Blue", "Blue", (38, 68, 138)),
    ("Olive Green", "Brown", (82, 96, 56)),
    ("Burgundy Wine", "Brown", (118, 34, 48)),
    ("Crystal Clear", "Crystal", (222, 226, 232)),
]


def _decode_image_rgba_bgr(
    image_bytes: bytes, max_dim: int = 640
) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
    """Decode bytes into orientation-corrected, aspect-preserved BGR image and optional alpha channel."""
    try:
        pil_img = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes)))
        if pil_img.mode in ("RGBA", "LA") or ("transparency" in pil_img.info):
            rgba = np.array(pil_img.convert("RGBA"))
            bgr = cv2.cvtColor(rgba[:, :, :3], cv2.COLOR_RGB2BGR)
            alpha = rgba[:, :, 3]
        else:
            rgb = np.array(pil_img.convert("RGB"))
            bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
            alpha = None
    except Exception:
        nparr = np.frombuffer(image_bytes, np.uint8)
        bgr = cv2.imdecode(nparr, cv2.IMREAD_UNCHANGED)
        if bgr is None or bgr.size == 0:
            return None, None
        if len(bgr.shape) == 3 and bgr.shape[2] == 4:
            alpha = bgr[:, :, 3]
            bgr = bgr[:, :, :3]
        else:
            if len(bgr.shape) == 2:
                bgr = cv2.cvtColor(bgr, cv2.COLOR_GRAY2BGR)
            alpha = None

    h, w = bgr.shape[:2]
    longest = max(h, w)
    if longest > max_dim:
        scale = max_dim / float(longest)
        nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
        bgr = cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_AREA)
        if alpha is not None:
            alpha = cv2.resize(alpha, (nw, nh), interpolation=cv2.INTER_AREA)
    return bgr, alpha


def _extract_foreground_mask(bgr: np.ndarray, alpha: Optional[np.ndarray]) -> Tuple[np.ndarray, np.ndarray, bool]:
    """
    Segment eyewear pixels cleanly:
      1. Preserves existing alpha transparency when provided.
      2. Uses mild CLAHE contrast normalization on low-contrast images,
         edge-preserving bilateral smoothing + adaptive studio-background distance
         + multi-scale Canny/Scharr edge fusion (preserving crisp polygonal corners),
         and strips bottom studio floor shadows.
      3. Returns (clean_fg_mask, closed_contour_mask, has_alpha).
    """
    from ai.try_on.frame_processor import _strip_studio_floor_shadow

    h, w = bgr.shape[:2]
    if alpha is not None:
        transparent_ratio = float(np.mean(alpha < 220))
        opaque_ratio = float(np.mean(alpha >= 40))
        if transparent_ratio > 0.10 and opaque_ratio > 0.03:
            mask = np.where(alpha >= 40, 255, 0).astype(np.uint8)
            closed = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)))
            return mask, closed, True

    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    l_ch = lab[:, :, 0]
    if float(np.std(l_ch)) < 28.0:
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        lab[:, :, 0] = clahe.apply(l_ch)
        bgr_proc = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    else:
        bgr_proc = bgr

    smoothed = cv2.bilateralFilter(bgr_proc, d=5, sigmaColor=30, sigmaSpace=30)
    border = max(4, min(h, w) // 16)
    border_pixels = np.concatenate([
        smoothed[:border, :, :].reshape(-1, 3),
        smoothed[-border:, :, :].reshape(-1, 3),
        smoothed[:, :border, :].reshape(-1, 3),
        smoothed[:, -border:, :].reshape(-1, 3),
    ], axis=0)
    bg_median = np.median(border_pixels, axis=0).astype(np.float32)

    diff = np.linalg.norm(smoothed.astype(np.float32) - bg_median, axis=2)
    gray = cv2.cvtColor(smoothed, cv2.COLOR_BGR2GRAY)
    bg_std = float(np.mean(np.std(border_pixels.astype(np.float32), axis=0)))
    thresh = max(16.0, min(50.0, bg_std * 2.5 + 14.0))

    color_mask = (diff > thresh).astype(np.uint8) * 255
    edges = cv2.Canny(cv2.GaussianBlur(gray, (3, 3), 0), 28, 95)
    gx = cv2.Scharr(gray, cv2.CV_32F, 1, 0)
    gy = cv2.Scharr(gray, cv2.CV_32F, 0, 1)
    grad_mag = cv2.magnitude(gx, gy)
    grad_mask = (grad_mag > 85.0).astype(np.uint8) * 255
    edge_union = cv2.bitwise_or(edges, grad_mask)
    edges_dilated = cv2.dilate(edge_union, cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)))
    combined = cv2.bitwise_or(color_mask, edges_dilated)

    combined = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)))
    combined = cv2.morphologyEx(combined, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3)))
    combined = _strip_studio_floor_shadow(combined)
    closed = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)))
    return combined, closed, False


def _classify_color_rich(
    bgr: np.ndarray, fg_mask: np.ndarray
) -> Tuple[str, str, float, Optional[str], str, bool]:
    """
    Identify dominant frame colour, colour family, confidence, optional secondary
    colour, finish (Matte / Glossy / Brushed / Transparent), and metallic appearance.
    """
    ys, xs = np.where(fg_mask > 0)
    if len(ys) < 30:
        return "Unknown", "Classic", 0.0, None, "Unknown", False

    pixels_bgr = bgr[ys, xs]
    pixels_rgb = pixels_bgr[:, ::-1]
    hsv = cv2.cvtColor(pixels_bgr.reshape(-1, 1, 3), cv2.COLOR_BGR2HSV).reshape(-1, 3)

    non_glare = (hsv[:, 2] < 242) | (hsv[:, 1] > 30)
    filtered_rgb = pixels_rgb[non_glare] if np.sum(non_glare) >= 25 else pixels_rgb
    filtered_hsv = hsv[non_glare] if np.sum(non_glare) >= 25 else hsv

    mean_v = float(np.mean(filtered_hsv[:, 2]))
    mean_s = float(np.mean(filtered_hsv[:, 1]))
    std_v = float(np.std(filtered_hsv[:, 2]))
    std_h = float(np.std(filtered_hsv[:, 0]))

    if mean_v > 195 and mean_s < 28:
        return "Crystal Clear", "Crystal", 0.74, None, "Transparent", False

    median_rgb = np.median(filtered_rgb, axis=0).astype(np.float32)

    brown_mask = (filtered_hsv[:, 0] >= 8) & (filtered_hsv[:, 0] <= 26) & (filtered_hsv[:, 1] > 45)
    dark_mask = filtered_hsv[:, 2] < 70
    if np.mean(brown_mask) > 0.25 and np.mean(dark_mask) > 0.15 and std_v > 32:
        sec = "Gold" if np.mean(filtered_hsv[:, 2] > 160) > 0.10 else None
        return "Havana Tortoise", "Tortoise", 0.84, sec, "Glossy", False

    sample_lab = cv2.cvtColor(np.uint8([[median_rgb]]), cv2.COLOR_RGB2LAB)[0, 0].astype(np.float32)

    best_name, best_family, best_dist = "Unknown", "Classic", 9999.0
    for cname, cfamily, ref_rgb in _COLOR_PALETTE_LAB:
        ref_lab = cv2.cvtColor(np.uint8([[ref_rgb]]), cv2.COLOR_RGB2LAB)[0, 0].astype(np.float32)
        dist = float(np.linalg.norm(sample_lab - ref_lab))
        if dist < best_dist:
            best_dist = dist
            best_name = cname
            best_family = cfamily

    # Differentiate Silver vs Charcoal Gunmetal / Grey, and Gold vs Rose Gold
    med_h = float(np.median(filtered_hsv[:, 0]))
    if best_family in ("Black", "Silver") and mean_s < 35:
        if mean_v > 152:
            best_name, best_family = "Brushed Silver", "Silver"
        elif mean_v >= 72:
            best_name, best_family = "Gunmetal Grey", "Black"
        else:
            best_name, best_family = "Matte Black", "Black"
    elif best_name in ("Brushed Gold", "Rose Gold"):
        # Positive Lab a* + reddish hue distinguishes Rose Gold from yellow Gold
        if float(sample_lab[1]) >= 134.0 or med_h <= 15 or med_h >= 166:
            best_name, best_family = "Rose Gold", "Gold"
        else:
            best_name, best_family = "Brushed Gold", "Gold"

    is_metallic = best_family in ("Silver", "Gold") or ("Gunmetal" in best_name and std_v > 28)
    if mean_s < 28 and mean_v > 185:
        finish = "Transparent"
    elif is_metallic:
        finish = "Brushed" if std_v < 45 else "Polished"
    elif std_v > 34:
        finish = "Glossy"
    else:
        finish = "Matte"

    # Check for a distinct secondary colour cluster (>= 18% of foreground pixels)
    secondary_color: Optional[str] = None
    if len(filtered_rgb) >= 60:
        step = max(1, len(filtered_rgb) // 250)
        sub_lab = cv2.cvtColor(filtered_rgb[::step].reshape(-1, 1, 3), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
        dists_from_primary = np.linalg.norm(sub_lab - sample_lab, axis=1)
        far_pts = sub_lab[dists_from_primary > 38.0]
        if len(far_pts) >= max(8, int(len(sub_lab) * 0.18)):
            sec_med = np.median(far_pts, axis=0)
            sec_best_name, sec_best_dist = None, 9999.0
            for cname, _, ref_rgb in _COLOR_PALETTE_LAB:
                ref_lab = cv2.cvtColor(np.uint8([[ref_rgb]]), cv2.COLOR_RGB2LAB)[0, 0].astype(np.float32)
                d = float(np.linalg.norm(sec_med - ref_lab))
                if d < sec_best_dist:
                    sec_best_dist = d
                    sec_best_name = cname
            if sec_best_name and sec_best_name != best_name and sec_best_dist < 55.0:
                secondary_color = sec_best_name

    conf = max(0.45, min(0.92, 1.0 - (best_dist / 130.0)))
    if std_h > 45 and mean_s < 25 and mean_v > 215:
        return "Unknown", "Classic", 0.35, None, "Unknown", False

    return best_name, best_family, round(conf, 2), secondary_color, finish, is_metallic


def _classify_color(bgr: np.ndarray, fg_mask: np.ndarray) -> Tuple[str, str, float]:
    """Backward-compatible wrapper returning (color_name, color_family, confidence)."""
    c_name, c_fam, c_conf, _, _, _ = _classify_color_rich(bgr, fg_mask)
    return c_name, c_fam, c_conf


def _analyze_sunglasses_lens_tint(
    bgr: np.ndarray, bbox: Tuple[int, int, int, int]
) -> Tuple[Optional[str], bool]:
    """Inspect left/right lens interior regions to identify visible sunglass tint & gradient."""
    x, y, bw, bh = bbox
    if bw < 30 or bh < 16:
        return None, False

    roi = bgr[y : y + bh, x : x + bw]
    rh, rw = roi.shape[:2]
    left_lens = roi[int(rh * 0.24) : int(rh * 0.78), int(rw * 0.14) : int(rw * 0.38)]
    right_lens = roi[int(rh * 0.24) : int(rh * 0.78), int(rw * 0.62) : int(rw * 0.86)]
    if left_lens.size == 0 or right_lens.size == 0:
        return None, False

    lens_bgr = np.concatenate([left_lens.reshape(-1, 3), right_lens.reshape(-1, 3)], axis=0)
    lens_lab = cv2.cvtColor(lens_bgr.reshape(-1, 1, 3), cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
    lens_hsv = cv2.cvtColor(lens_bgr.reshape(-1, 1, 3), cv2.COLOR_BGR2HSV).reshape(-1, 3)

    mean_l = float(np.mean(lens_lab[:, 0]))
    if mean_l > 215.0:
        return "Light / Clear Tint", False

    # Gradient check: top third of lens interior noticeably darker than bottom third
    top_l = float(np.mean(cv2.cvtColor(left_lens[: max(2, left_lens.shape[0] // 3), :], cv2.COLOR_BGR2LAB)[:, :, 0]))
    bot_l = float(np.mean(cv2.cvtColor(left_lens[max(2, (2 * left_lens.shape[0]) // 3) :, :], cv2.COLOR_BGR2LAB)[:, :, 0]))
    is_gradient = (bot_l - top_l) >= 22.0

    med_h = float(np.median(lens_hsv[:, 0]))
    mean_s = float(np.mean(lens_hsv[:, 1]))
    if mean_s < 32:
        tint = "Dark Smoke Tint" if mean_l < 110 else "Grey Tint"
    elif 8 <= med_h <= 28:
        tint = "Brown / Amber Tint"
    elif 35 <= med_h <= 85:
        tint = "Green / G-15 Tint"
    elif 90 <= med_h <= 130:
        tint = "Blue Tint"
    else:
        tint = "Rose / Violet Tint"

    if is_gradient:
        tint = f"Gradient {tint}"
    return tint, is_gradient


def _analyze_rim_and_material(
    bgr: np.ndarray, fg_mask: np.ndarray, bbox: Tuple[int, int, int, int]
) -> Tuple[str, str, float, Dict[str, float]]:
    """Estimate rim type (Full-Rim / Semi-Rimless / Rimless), material appearance, and rim structural cues."""
    x, y, bw, bh = bbox
    if bw < 20 or bh < 12:
        return "Unknown", "Unknown", 0.0, {"topDensity": 0.0, "botDensity": 0.0, "fgDensity": 0.0}

    roi_mask = fg_mask[y : y + bh, x : x + bw]
    roi_bgr = bgr[y : y + bh, x : x + bw]

    fg_density = float(np.mean(roi_mask > 0))
    top_band = roi_mask[: max(2, bh // 3), :]
    bot_band = roi_mask[max(2, (2 * bh) // 3) :, :]
    top_density = float(np.mean(top_band > 0))
    bot_density = float(np.mean(bot_band > 0))

    col_sums = np.sum(roi_mask > 0, axis=0)
    non_zero_cols = col_sums[col_sums > 0]
    median_thickness_ratio = float(np.median(non_zero_cols) / max(1, bh)) if len(non_zero_cols) else 0.0

    if fg_density < 0.14 and median_thickness_ratio < 0.14:
        rim_type = "Rimless"
    elif top_density > bot_density * 2.8 and bot_density < 0.05:
        rim_type = "Semi-Rimless"
    else:
        rim_type = "Full-Rim"

    fg_vals = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)[roi_mask > 0]
    if len(fg_vals) < 20:
        return rim_type, "Unknown", 0.35, {
            "topDensity": round(top_density, 3),
            "botDensity": round(bot_density, 3),
            "fgDensity": round(fg_density, 3),
        }

    p90 = float(np.percentile(fg_vals, 90))
    p25 = float(np.percentile(fg_vals, 25))
    specular_spread = p90 - p25

    if rim_type == "Rimless":
        material = "Titanium" if specular_spread > 45 else "Metal"
    elif median_thickness_ratio < 0.22 and specular_spread > 50:
        material = "Metal" if median_thickness_ratio > 0.12 else "Titanium"
    elif fg_density >= 0.22 or median_thickness_ratio >= 0.24:
        material = "Acetate"
    else:
        material = "Acetate" if specular_spread < 42 else "Metal"

    conf = 0.78 if fg_density >= 0.10 else 0.58
    rim_cues = {
        "topDensity": round(top_density, 3),
        "botDensity": round(bot_density, 3),
        "fgDensity": round(fg_density, 3),
    }
    return rim_type, material, conf, rim_cues


def _resample_contour(cnt: np.ndarray, num_points: int = 64) -> np.ndarray:
    """Resample closed contour to equidistant points along its perimeter."""
    pts = cnt.reshape(-1, 2).astype(np.float32)
    if len(pts) < 4:
        return pts
    closed = np.vstack([pts, pts[0]])
    segs = np.linalg.norm(np.diff(closed, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(segs)])
    total = cum[-1]
    if total <= 1e-5:
        return pts
    sample_dists = np.linspace(0.0, total, num_points, endpoint=False)
    rx = np.interp(sample_dists, cum, closed[:, 0])
    ry = np.interp(sample_dists, cum, closed[:, 1])
    return np.stack([rx, ry], axis=1)


def _compute_contour_geometry(
    cnt: np.ndarray, is_left_side: bool
) -> Dict[str, float]:
    """
    Extract rich geometric descriptors from a single eye-rim contour:
      - aspect ratio, circularity, extent, rectangularity, solidity
      - ellipse & circle fit radial RMSE (separates smooth Round/Oval from polygonal shapes)
      - multi-scale perimeter curvature smoothness, straight-edge fraction & corner peaks
      - polygonal corner counts (approxPolyDP at coarse & fine tolerances)
      - top-vs-bottom taper, flatness, & outer-corner upsweep
      - log-transformed Hu moments
    """
    lx, ly, lw, lh = cv2.boundingRect(cnt)
    area = max(1.0, float(cv2.contourArea(cnt)))
    perim = max(1.0, float(cv2.arcLength(cnt, True)))
    aspect = lw / max(1.0, float(lh))
    circ = (4.0 * np.pi * area) / (perim ** 2)
    extent = area / max(1.0, float(lw * lh))

    hull = cv2.convexHull(cnt)
    hull_area = max(1.0, float(cv2.contourArea(hull)))
    solidity = area / hull_area

    rect = cv2.minAreaRect(cnt)
    rect_area = max(1.0, float(rect[1][0] * rect[1][1]))
    rectangularity = min(1.0, area / rect_area)

    # Ellipse-fit residual: smooth circles & ovals sit within ~1-4% radial RMSE
    ellipse_rmse = 0.12
    if len(cnt) >= 6:
        try:
            (ecx, ecy), (ma, MA), angle_deg = cv2.fitEllipse(cnt)
            a = max(1.0, ma / 2.0)
            b = max(1.0, MA / 2.0)
            rad = np.deg2rad(angle_deg)
            cos_a, sin_a = np.cos(rad), np.sin(rad)
            pts = cnt.reshape(-1, 2).astype(np.float32)
            dx = pts[:, 0] - ecx
            dy = pts[:, 1] - ecy
            xr = dx * cos_a + dy * sin_a
            yr = -dx * sin_a + dy * cos_a
            r_norm = np.sqrt((xr / a) ** 2 + (yr / b) ** 2)
            ellipse_rmse = float(np.sqrt(np.mean((r_norm - 1.0) ** 2)))
        except Exception:
            ellipse_rmse = 0.10

    # Circle-fit radial CV from centroid
    pts_c = cnt.reshape(-1, 2).astype(np.float32)
    cx_m, cy_m = float(np.mean(pts_c[:, 0])), float(np.mean(pts_c[:, 1]))
    radii = np.sqrt((pts_c[:, 0] - cx_m) ** 2 + (pts_c[:, 1] - cy_m) ** 2)
    circle_rmse = float(np.std(radii) / max(1.0, float(np.mean(radii))))

    # Curvature & corner concentration along 96-point resampled perimeter
    res = _resample_contour(cnt, 96)
    n = len(res)
    straight_frac = 0.0
    curvature_cv = 1.0
    corner_peaks = 4
    max_turn_deg = 0.0
    p90_turn_deg = 0.0
    if n >= 24:
        k = 3
        turns = np.zeros(n, dtype=np.float32)
        for i in range(n):
            v1 = res[i] - res[(i - k) % n]
            v2 = res[(i + k) % n] - res[i]
            n1 = np.linalg.norm(v1)
            n2 = np.linalg.norm(v2)
            if n1 > 1e-4 and n2 > 1e-4:
                cos_t = np.clip(np.dot(v1, v2) / (n1 * n2), -1.0, 1.0)
                turns[i] = float(np.rad2deg(np.arccos(cos_t)))
        mean_turn = float(np.mean(turns)) + 1e-4
        curvature_cv = float(np.std(turns) / mean_turn)
        straight_frac = float(np.mean(turns < 9.5))
        max_turn_deg = float(np.max(turns))
        p90_turn_deg = float(np.percentile(turns, 90))
        thresh_peak = max(16.0, mean_turn * 1.40)
        peaks = 0
        cooldown = 0
        for i in range(n):
            if cooldown > 0:
                cooldown -= 1
                continue
            prev_t = turns[(i - 1) % n]
            next_t = turns[(i + 1) % n]
            if turns[i] >= thresh_peak and turns[i] >= prev_t and turns[i] >= next_t:
                peaks += 1
                cooldown = 5
        corner_peaks = peaks

    approx_verts = len(cv2.approxPolyDP(cnt, 0.022 * perim, True))
    approx_verts_fine = len(cv2.approxPolyDP(cnt, 0.014 * perim, True))

    # Top third vs bottom third width + outer vs inner top upsweep + flatness
    mask_cnt = np.zeros((lh, lw), dtype=np.uint8)
    shifted = cnt.copy()
    shifted[:, 0, 0] -= lx
    shifted[:, 0, 1] -= ly
    cv2.drawContours(mask_cnt, [shifted], -1, 255, -1)

    top_band = mask_cnt[: max(2, lh // 3), :] > 0
    mid_band = mask_cnt[max(1, lh // 3) : max(2, (2 * lh) // 3), :] > 0
    bot_band = mask_cnt[max(2, (2 * lh) // 3) :, :] > 0
    top_w = float(np.mean(np.sum(top_band, axis=1)))
    mid_w = float(np.mean(np.sum(mid_band, axis=1)))
    bot_w = float(np.mean(np.sum(bot_band, axis=1)))
    taper = top_w / max(1.0, bot_w)
    bot_to_mid = bot_w / max(1.0, mid_w)

    # Top & bottom flatness across middle 50% of lens width
    x_s, x_e = max(0, int(lw * 0.25)), min(lw, int(lw * 0.75))
    top_ys: List[float] = []
    bot_ys: List[float] = []
    for col in range(x_s, x_e):
        col_ys = np.where(mask_cnt[:, col] > 0)[0]
        if len(col_ys):
            top_ys.append(float(col_ys[0]))
            bot_ys.append(float(col_ys[-1]))
    top_flatness = float(np.std(top_ys) / max(1.0, float(lh))) if len(top_ys) >= 4 else 0.10
    bot_flatness = float(np.std(bot_ys) / max(1.0, float(lh))) if len(bot_ys) >= 4 else 0.10

    # Outer upper upsweep: compare y_min of outer quarter vs inner quarter
    q = max(2, lw // 4)
    left_ys = np.where(mask_cnt[:, :q] > 0)[0]
    right_ys = np.where(mask_cnt[:, lw - q :] > 0)[0]
    outer_top_y = float(np.min(left_ys)) if (is_left_side and len(left_ys)) else (
        float(np.min(right_ys)) if (not is_left_side and len(right_ys)) else 0.0
    )
    inner_top_y = float(np.min(right_ys)) if (is_left_side and len(right_ys)) else (
        float(np.min(left_ys)) if (not is_left_side and len(left_ys)) else 0.0
    )
    upsweep_ratio = (inner_top_y - outer_top_y) / max(1.0, float(lh))

    moments = cv2.moments(mask_cnt)
    hu = cv2.HuMoments(moments).flatten()
    hu_logs = [-np.sign(h_v) * np.log10(abs(h_v) + 1e-12) for h_v in hu[:3]]

    return {
        "aspect": aspect,
        "circularity": circ,
        "extent": extent,
        "rectangularity": rectangularity,
        "solidity": solidity,
        "ellipseRmse": ellipse_rmse,
        "circleRmse": circle_rmse,
        "curvatureCv": curvature_cv,
        "straightFraction": straight_frac,
        "cornerPeaks": float(corner_peaks),
        "maxTurnDeg": max_turn_deg,
        "p90TurnDeg": p90_turn_deg,
        "approxVerts": float(approx_verts),
        "approxVertsFine": float(approx_verts_fine),
        "taper": taper,
        "botToMid": bot_to_mid,
        "topFlatness": top_flatness,
        "botFlatness": bot_flatness,
        "upsweepRatio": upsweep_ratio,
        "hu0": float(hu_logs[0]),
        "hu1": float(hu_logs[1]),
        "hu2": float(hu_logs[2]),
    }


def _extract_eye_rim_contours(
    fg_mask: np.ndarray, bbox: Tuple[int, int, int, int]
) -> Tuple[List[Tuple[np.ndarray, bool]], float]:
    """
    Extract left & right eye-rim outlines from the frame ROI,
    measuring bilateral symmetry. Prefers clean interior eye-rim apertures,
    and falls back cleanly to bridge-trimmed left/right solid rim silhouettes.
    """
    x, y, bw, bh = bbox
    raw_roi = fg_mask[y : y + bh, x : x + bw]
    # Pad by 6px so rims touching the tight bbox edge don't falsely fail touches_border
    pad = 6
    roi = cv2.copyMakeBorder(raw_roi, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
    ph, pw = roi.shape[:2]
    roi_area = float(bw * bh)

    inv = cv2.bitwise_not(roi)
    contours, _ = cv2.findContours(inv, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)

    interior: List[Tuple[np.ndarray, bool]] = []
    for cnt in contours:
        cx, cy, cw, ch = cv2.boundingRect(cnt)
        area = cv2.contourArea(cnt)
        touches_border = cx <= 1 or cy <= 1 or (cx + cw) >= (pw - 1) or (cy + ch) >= (ph - 1)
        if not touches_border and (0.04 * roi_area) <= area <= (0.45 * roi_area) and cw >= 10 and ch >= 10:
            center_x = cx + cw / 2.0
            interior.append((cnt, center_x < (pw / 2.0)))

    if len(interior) >= 2:
        interior.sort(key=lambda t: cv2.contourArea(t[0]), reverse=True)
        lefts = [t for t in interior if t[1]]
        rights = [t for t in interior if not t[1]]
        if lefts and rights:
            raw_chosen = [lefts[0], rights[0]]
        else:
            raw_chosen = interior[:2]
        chosen: List[Tuple[np.ndarray, bool]] = []
        for cnt_i, is_l in raw_chosen:
            area_i = max(1.0, float(cv2.contourArea(cnt_i)))
            perim_i = max(1.0, float(cv2.arcLength(cnt_i, True)))
            circ_i = (4.0 * np.pi * area_i) / (perim_i ** 2)
            hull_i = cv2.convexHull(cnt_i)
            hull_area_i = max(1.0, float(cv2.contourArea(hull_i)))
            if circ_i < 0.48 or (area_i / hull_area_i) < 0.78:
                chosen.append((hull_i, is_l))
            else:
                chosen.append((cnt_i, is_l))
        la = cv2.contourArea(chosen[0][0])
        ra = cv2.contourArea(chosen[1][0])
        symmetry = min(la, ra) / max(1.0, max(la, ra))
        return chosen, round(float(symmetry), 2)

    # Fallback: trim central bridge & outer temple stalks, then solidify lens silhouette
    mid_pad = max(2, int(bw * 0.05))
    left_half = raw_roi[:, : max(4, (bw // 2) - mid_pad)].copy()
    right_half = raw_roi[:, min(bw - 4, (bw // 2) + mid_pad) :].copy()

    def _trim_outer_temple_stalk(half_mask: np.ndarray, is_left: bool) -> np.ndarray:
        """Trim thin horizontal outer temple/endpiece stalks that protrude past the lens rim."""
        hh, hw = half_mask.shape[:2]
        if hw < 24 or hh < 14:
            return half_mask
        col_heights = np.sum(half_mask > 0, axis=0)
        max_col_h = max(1, int(np.max(col_heights)))
        stalk_thresh = max(3, int(max_col_h * 0.24))
        out = half_mask.copy()
        if is_left:
            # Scan from outer left edge inward up to 16% of half-width
            limit = max(2, int(hw * 0.16))
            cut_x = 0
            for cx_i in range(limit):
                if col_heights[cx_i] <= stalk_thresh:
                    cut_x = cx_i + 1
                else:
                    break
            if cut_x > 0:
                out[:, :cut_x] = 0
        else:
            limit = max(2, int(hw * 0.16))
            cut_x = hw
            for cx_i in range(hw - 1, hw - limit - 1, -1):
                if col_heights[cx_i] <= stalk_thresh:
                    cut_x = cx_i
                else:
                    break
            if cut_x < hw:
                out[:, cut_x:] = 0
        return out

    def _solidify_half(half_mask: np.ndarray, is_left: bool) -> Optional[np.ndarray]:
        trimmed = _trim_outer_temple_stalk(half_mask, is_left)
        # Gently bridge small breaks (5x5 rect preserves crisp polygon corners)
        bridged = cv2.morphologyEx(
            trimmed, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        )
        cnts, _ = cv2.findContours(bridged, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not cnts:
            return None
        largest = max(cnts, key=cv2.contourArea)
        lx, ly, lw, lh = cv2.boundingRect(largest)
        area = cv2.contourArea(largest)
        hull = cv2.convexHull(largest)
        hull_area = max(1.0, float(cv2.contourArea(hull)))
        if (area / max(1.0, float(lw * lh)) < 0.42 or area / hull_area < 0.82) and len(largest) >= 5:
            # Thin open C-ring or broken rimless arc: use convex hull as solid lens silhouette
            return hull
        return largest

    chosen_outer: List[Tuple[np.ndarray, bool]] = []
    l_best = _solidify_half(left_half, True)
    r_best = _solidify_half(right_half, False)
    if l_best is not None:
        chosen_outer.append((l_best, True))
    if r_best is not None:
        chosen_outer.append((r_best, False))

    if len(chosen_outer) == 2:
        la = cv2.contourArea(chosen_outer[0][0])
        ra = cv2.contourArea(chosen_outer[1][0])
        symmetry = min(la, ra) / max(1.0, max(la, ra))
    else:
        symmetry = 0.70

    return chosen_outer, round(float(symmetry), 2)


SHAPE_FEATURE_KEYS: Tuple[str, ...] = (
    "aspect",
    "circularity",
    "extent",
    "rectangularity",
    "solidity",
    "ellipseRmse",
    "circleRmse",
    "curvatureCv",
    "straightFraction",
    "cornerPeaks",
    "maxTurnDeg",
    "p90TurnDeg",
    "approxVerts",
    "approxVertsFine",
    "taper",
    "botToMid",
    "topFlatness",
    "botFlatness",
    "upsweepRatio",
    "hu0",
    "hu1",
    "hu2",
    "frameAspectRatio",
    "symmetry",
    "topDensity",
    "botDensity",
    "fgDensity",
)

_SHAPE_MODEL_PATH = os.path.join(os.path.dirname(__file__), "shape_model.joblib")
_SHAPE_MODEL_CACHE: Optional[Any] = None
_SHAPE_MODEL_LOADED: bool = False


def _load_shape_model() -> Optional[Any]:
    """Lazily load the trained scikit-learn frame shape classifier if available."""
    global _SHAPE_MODEL_CACHE, _SHAPE_MODEL_LOADED
    if _SHAPE_MODEL_LOADED:
        return _SHAPE_MODEL_CACHE
    _SHAPE_MODEL_LOADED = True
    if os.path.exists(_SHAPE_MODEL_PATH):
        try:
            _SHAPE_MODEL_CACHE = joblib.load(_SHAPE_MODEL_PATH)
        except Exception:
            _SHAPE_MODEL_CACHE = None
    return _SHAPE_MODEL_CACHE


def reload_shape_model() -> Optional[Any]:
    """Force reload of the trained frame shape classifier from disk."""
    global _SHAPE_MODEL_LOADED
    _SHAPE_MODEL_LOADED = False
    return _load_shape_model()


def extract_shape_feature_vector(
    avg_feats: Dict[str, float],
    rim_cues: Dict[str, float],
    frame_aspect: float,
    symmetry: float,
) -> np.ndarray:
    """Build the canonical 27-dimensional feature vector shared between training and inference."""
    merged: Dict[str, float] = dict(avg_feats)
    merged["frameAspectRatio"] = float(frame_aspect)
    merged["symmetry"] = float(symmetry)
    merged["topDensity"] = float(rim_cues.get("topDensity", 0.0))
    merged["botDensity"] = float(rim_cues.get("botDensity", 0.0))
    merged["fgDensity"] = float(rim_cues.get("fgDensity", 0.0))
    return np.array([float(merged.get(k, 0.0)) for k in SHAPE_FEATURE_KEYS], dtype=np.float32)


def _classify_frame_shape(
    fg_mask: np.ndarray,
    bbox: Tuple[int, int, int, int],
    rim_type: str,
    rim_cues: Dict[str, float],
    use_ml_model: bool = True,
) -> Tuple[str, float, List[str], Dict[str, float], Dict[str, Any]]:
    """
    Classify the overall spectacle FRAME SHAPE across supported categories using
    a hybrid of geometric contour analysis and a trained ML classifier.

    Returns (frame_shape, confidence, alternative_shapes, all_scores, visual_proportions).
    """
    x, y, bw, bh = bbox
    frame_aspect = round(bw / max(1, bh), 2)
    if bw < 24 or bh < 14:
        return "Other / Unknown", 0.0, [], {}, {"imageBasedEstimateOnly": True}

    rim_pairs, symmetry = _extract_eye_rim_contours(fg_mask, bbox)
    if not rim_pairs:
        return "Other / Unknown", 0.25, [], {}, {
            "frameAspectRatio": frame_aspect,
            "imageBasedEstimateOnly": True,
        }

    feats = [_compute_contour_geometry(cnt, is_left) for cnt, is_left in rim_pairs]
    avg = {k: float(np.mean([f[k] for f in feats])) for k in feats[0].keys()}

    aspect = avg["aspect"]
    circ = avg["circularity"]
    extent = avg["extent"]
    ellipse_rmse = avg["ellipseRmse"]
    curv_cv = avg["curvatureCv"]
    straight_frac = avg["straightFraction"]
    corner_peaks = avg["cornerPeaks"]
    verts = avg["approxVerts"]
    verts_fine = avg["approxVertsFine"]
    taper = avg["taper"]
    bot_to_mid = avg["botToMid"]
    top_flat = avg["topFlatness"]
    upsweep = avg["upsweepRatio"]

    is_smooth_curved = (ellipse_rmse <= 0.045) and (straight_frac < 0.28) and (curv_cv < 0.58)
    is_polygonal = (straight_frac >= 0.28) or (ellipse_rmse >= 0.042) or (curv_cv >= 0.62)

    scores: Dict[str, float] = {
        "Round": 0.0,
        "Oval": 0.0,
        "Square": 0.0,
        "Rectangle": 0.0,
        "Hexagonal": 0.0,
        "Octagonal": 0.0,
        "Geometric": 0.0,
        "Cat-Eye": 0.0,
        "Aviator": 0.0,
        "Wayfarer": 0.0,
        "Browline / Clubmaster": 0.0,
        "Butterfly": 0.0,
        "Rimless": 0.0,
        "Semi-Rimless": 0.0,
        "D-Frame": 0.0,
        "Navigator": 0.0,
        "Panto": 0.0,
        "Oversized": 0.0,
    }

    # 1. Round: circularity high, aspect near 1.0, smooth curvature without polygon corners
    if 0.84 <= aspect <= 1.18:
        round_score = 0.45 * min(1.0, circ / 0.88) + 0.35 * max(0.0, 1.0 - ellipse_rmse / 0.08) + 0.20 * max(0.0, 1.0 - straight_frac)
        if is_smooth_curved:
            round_score = min(0.98, round_score + 0.14)
        elif curv_cv >= 0.65 and straight_frac >= 0.28:
            round_score *= 0.55  # Penalize polygonal hexagons/octagons/geometric with sharp corners
        if abs(aspect - 1.0) <= 0.10 and is_smooth_curved:
            round_score = max(round_score, 0.88)
        scores["Round"] = round_score
    else:
        scores["Round"] = max(0.0, 0.30 - abs(aspect - 1.0) * 0.5)

    # 2. Oval: elliptical curve wider than tall, smooth perimeter (penalize flat tops & sharp polygon corners)
    if 1.16 <= aspect <= 1.85:
        oval_score = 0.40 * min(1.0, circ / 0.84) + 0.40 * max(0.0, 1.0 - ellipse_rmse / 0.075) + 0.20 * max(0.0, 1.0 - straight_frac)
        if is_smooth_curved:
            oval_score = min(0.96, oval_score + 0.12)
        elif straight_frac >= 0.32 or curv_cv >= 0.72:
            oval_score *= 0.48
        if top_flat <= 0.015 and corner_peaks >= 5:
            oval_score *= 0.52
        if taper >= 1.25 or upsweep >= 0.08:
            oval_score *= 0.65
        scores["Oval"] = oval_score

    top_d = rim_cues.get("topDensity", 0.0)
    bot_d = rim_cues.get("botDensity", 0.0)
    brow_ratio = top_d / max(0.02, bot_d)
    is_browline_profile = (rim_type == "Semi-Rimless" or (brow_ratio >= 1.85 and top_d >= 0.45)) and bot_to_mid >= 0.88

    # 3. Square & Rectangle: 4 straight sides, high extent, low taper/upsweep
    rect_like = is_polygonal and extent >= 0.78 and upsweep < 0.08
    if rect_like:
        poly4_bonus = 0.20 if (3 <= corner_peaks <= 5 or 4 <= verts <= 5) else 0.06
        base_box = min(0.95, 0.45 * min(1.0, extent / 0.92) + 0.35 * min(1.0, straight_frac / 0.65) + poly4_bonus)
        if taper >= 1.12 or (verts >= 7 and corner_peaks >= 6):
            base_box *= 0.60
        if is_browline_profile:
            base_box *= 0.65
        if 0.84 <= aspect <= 1.20:
            scores["Square"] = base_box
            scores["Rectangle"] = base_box * 0.55
        elif aspect > 1.20:
            scores["Rectangle"] = base_box
            scores["Square"] = base_box * 0.50

    # 4. Hexagonal / Octagonal / Geometric (requires polygonal straight edges or distinct corner peaks, never smooth Round!)
    if is_polygonal and not is_smooth_curved:
        hex_vert_match = 1.0 if (round(verts) == 6 or round(corner_peaks) == 6) else (
            0.55 if (5 <= verts <= 7 and corner_peaks >= 5) else 0.0
        )
        if hex_vert_match > 0 and (ellipse_rmse >= 0.025 or curv_cv >= 0.60):
            hex_score = min(0.94, 0.45 * hex_vert_match + 0.35 * min(1.0, straight_frac / 0.55) + 0.20 * min(1.0, curv_cv))
            if taper >= 1.18 and bot_to_mid <= 0.82:
                hex_score *= 0.55  # Asymmetric tapered polygons are Geometric rather than regular Hexagonal
            scores["Hexagonal"] = hex_score

        oct_vert_match = 1.0 if (round(verts) == 8 or round(corner_peaks) == 8) else (
            0.65 if (7 <= verts <= 9 and 7 <= corner_peaks <= 9) else 0.0
        )
        if oct_vert_match > 0 and curv_cv >= 0.60 and straight_frac >= 0.30 and taper < 1.16:
            scores["Octagonal"] = min(0.93, 0.45 * oct_vert_match + 0.35 * min(1.0, straight_frac / 0.48) + 0.20 * min(1.0, curv_cv))

        # Geometric: irregular 5/7-sided polygons, asymmetric/tapered faceted polygons (even with rounded corners),
        # or flat-top multi-corner polygons that are neither regular Square/Rectangle nor regular Hexagon/Octagon
        has_multi_corners = (
            round(verts) in (5, 7)
            or round(corner_peaks) in (5, 7)
            or (verts_fine >= 6 and taper >= 1.14 and straight_frac >= 0.30)
            or (verts >= 5 and extent < 0.84 and curv_cv >= 0.72 and straight_frac >= 0.28)
        )
        if has_multi_corners and upsweep < 0.045:
            geom_base = (
                0.48
                + 0.24 * min(1.0, curv_cv / 1.05)
                + 0.20 * min(1.0, straight_frac / 0.55)
                + (0.10 if top_flat <= 0.015 else 0.0)
            )
            if scores["Hexagonal"] < 0.74 and scores["Octagonal"] < 0.74 and scores["Square"] < 0.76:
                scores["Geometric"] = min(0.94, geom_base)

    # 5. Cat-Eye: upswept outer upper corners (both sharp vintage and soft modern cat-eyes)
    if upsweep >= 0.025:
        cat_score = min(0.95, 0.56 * min(1.0, upsweep / 0.12) + 0.24 * min(1.0, straight_frac / 0.60) + 0.20 * (1.0 if aspect >= 1.0 else 0.6))
        if rim_cues.get("fgDensity", 0.3) >= 0.15 and taper >= 1.08:
            cat_score = min(0.96, cat_score + 0.14)
        scores["Cat-Eye"] = cat_score

    # 6. Wayfarer: trapezoidal top wider than bottom, wide flat bottom (botToMid >= 0.76), sturdy rim
    if taper >= 1.12 and bot_to_mid >= 0.76 and upsweep < 0.09 and 1.02 <= aspect <= 1.78:
        way_score = min(0.93, 0.45 * min(1.0, (taper - 1.0) / 0.22) + 0.30 * min(1.0, extent / 0.86) + 0.25 * (1.0 if rim_type == "Full-Rim" else 0.7))
        if round(verts) >= 5 and bot_to_mid < 0.82:
            way_score *= 0.68
        scores["Wayfarer"] = way_score

    # 7. Aviator: flat/double-bar top, teardrop lower profile, smooth curved bottom (penalize faceted polygons)
    if taper >= 1.12 and bot_to_mid <= 0.88 and 0.90 <= aspect <= 1.38 and upsweep < 0.025:
        fg_d = rim_cues.get("fgDensity", 0.3)
        avi_score = min(0.94, 0.42 * min(1.0, (taper - 1.0) / 0.32) + 0.38 * min(1.0, (1.0 - bot_to_mid) / 0.25) + 0.20 * (1.0 if fg_d < 0.26 else 0.55))
        if straight_frac >= 0.34 and corner_peaks >= 6:
            avi_score *= 0.48
        elif fg_d >= 0.28 and rim_type == "Full-Rim":
            avi_score *= 0.65
        scores["Aviator"] = avi_score

    # 8. Browline / Clubmaster vs Semi-Rimless vs Rimless
    fg_density = rim_cues.get("fgDensity", 0.3)
    if rim_type == "Rimless" and fg_density < 0.08:
        scores["Rimless"] = min(0.90, 0.72 + (0.08 - fg_density) * 2.0)
    if is_browline_profile:
        if top_d >= 0.58 and brow_ratio >= 2.1:
            scores["Browline / Clubmaster"] = min(0.94, 0.68 + 0.26 * min(1.0, (brow_ratio - 1.75) / 1.5))
        elif rim_type == "Semi-Rimless":
            scores["Semi-Rimless"] = min(0.89, 0.64 + 0.22 * min(1.0, (brow_ratio - 1.5) / 1.5))
            scores["Browline / Clubmaster"] = min(0.84, scores["Semi-Rimless"] - 0.05)
        else:
            scores["Browline / Clubmaster"] = min(0.92, 0.66 + 0.26 * min(1.0, (brow_ratio - 1.75) / 1.5))

    # 9. Butterfly: dramatic outer-corner upsweep with taller flaring silhouette
    if upsweep >= 0.14 and aspect <= 1.22 and extent < 0.78:
        scores["Butterfly"] = min(0.88, 0.52 + 0.36 * min(1.0, upsweep / 0.24))

    # 10. Navigator: squared-off double-bridge aviator variant (high extent + flat brow)
    if 1.08 <= aspect <= 1.48 and extent >= 0.80 and top_d >= 0.32 and bot_to_mid <= 0.84 and taper >= 1.12 and rim_cues.get("fgDensity", 0.3) < 0.28:
        scores["Navigator"] = min(0.86, 0.52 + 0.22 * min(1.0, extent / 0.90) + 0.12 * min(1.0, (taper - 1.0) / 0.28))

    # 11. D-Frame: flat upper brow with rounded lower bowl (moderate aspect, smooth bottom)
    if 1.08 <= aspect <= 1.48 and not is_browline_profile and 0.72 <= extent <= 0.84 and 0.24 <= straight_frac <= 0.48 and upsweep < 0.07 and taper < 1.12:
        scores["D-Frame"] = min(0.82, 0.50 + 0.24 * min(1.0, circ / 0.85))

    # 12. Panto: rounded bowl slightly flatter across the top
    if 0.96 <= aspect <= 1.22 and ellipse_rmse > 0.032 and ellipse_rmse <= 0.068 and 0.16 <= straight_frac <= 0.34 and upsweep < 0.06 and bot_to_mid < 0.96:
        scores["Panto"] = min(0.82, 0.48 + 0.25 * min(1.0, circ / 0.86))

    # 13. Oversized: unusually deep overall silhouette (frameAspectRatio <= 2.15) with thick rims
    if frame_aspect <= 2.15 and aspect <= 1.18 and fg_density >= 0.22 and rim_type == "Full-Rim":
        scores["Oversized"] = min(0.78, 0.45 + 0.28 * min(1.0, (2.25 - frame_aspect) / 0.6))

    # Blend with trained scikit-learn ML classifier when available
    ml_bundle = _load_shape_model() if use_ml_model else None
    if ml_bundle is not None:
        try:
            clf = ml_bundle["model"]
            feat_vec = extract_shape_feature_vector(avg, rim_cues, frame_aspect, symmetry).reshape(1, -1)
            probs = clf.predict_proba(feat_vec)[0]
            for cls_name, prob in zip(clf.classes_, probs):
                if cls_name in scores:
                    rule_s = scores[cls_name]
                    scores[cls_name] = 0.55 * float(prob) + 0.45 * rule_s
        except Exception:
            pass

    sorted_scores = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    best_shape, best_score = sorted_scores[0]
    second_score = sorted_scores[1][1] if len(sorted_scores) > 1 else 0.0
    margin = best_score - second_score

    # Always provide 2nd-best and 3rd-best predictions when non-trivial
    alternatives = [s for s, sc in sorted_scores[1:3] if sc >= 0.05]

    proportions = {
        "frameAspectRatio": frame_aspect,
        "eyeRimAspectRatio": round(aspect, 2),
        "circularity": round(circ, 2),
        "ellipseFitError": round(ellipse_rmse, 3),
        "straightEdgeRatio": round(straight_frac, 2),
        "symmetryScore": symmetry,
        "topToBottomTaper": round(taper, 2),
        "outerCornerUpsweep": round(upsweep, 2),
        "imageBasedEstimateOnly": True,
    }

    if best_score < 0.36:
        return "Other / Unknown", round(best_score, 2), alternatives, {k: round(v, 2) for k, v in sorted_scores[:5]}, proportions

    calibrated_conf = round(min(0.96, max(0.38, best_score * 0.78 + min(0.22, margin * 0.55))), 2)
    return best_shape, calibrated_conf, alternatives, {k: round(v, 2) for k, v in sorted_scores[:5]}, proportions


class FrameVisualAnalyzer:
    """
    Analyzes 1-3 product photos of a single spectacle product to identify
    overall Frame Shape and visible design attributes (colour, material,
    rim type, style, visual proportions) without Lens Shape or fabricated specs.
    """

    def analyze_images(
        self,
        image_bytes_list: List[bytes],
        frame_shape: Optional[str] = None,
        brand: Optional[str] = None,
        category: Optional[str] = None,
    ) -> Dict[str, Any]:
        is_sunglasses = bool(category and "sun" in category.lower())
        if not image_bytes_list:
            return {
                "success": False,
                "error": "At least one spectacle image is required for analysis.",
            }

        view_results: List[Dict[str, Any]] = []
        for idx, img_bytes in enumerate(image_bytes_list[:3]):
            bgr, alpha = _decode_image_rgba_bgr(img_bytes)
            if bgr is None:
                continue
            h, w = bgr.shape[:2]
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
            fg_mask, closed_mask, has_alpha = _extract_foreground_mask(bgr, alpha)
            ys, xs = np.where(fg_mask > 0)
            fg_coverage = float(len(ys)) / max(1.0, float(h * w))
            clarity_ok = (w >= 60 and h >= 60 and laplacian_var >= 12.0 and fg_coverage >= 0.015)

            if len(ys) < 40:
                view_results.append({
                    "viewIndex": idx,
                    "resolution": f"{w}x{h}",
                    "laplacianSharpness": round(laplacian_var, 1),
                    "isClaritySufficient": False,
                    "hasTransparentBackground": has_alpha,
                    "color": "Unknown",
                    "color_family": "Classic",
                    "color_conf": 0.0,
                    "secondary_color": None,
                    "color_finish": "Unknown",
                    "is_metallic": False,
                    "lens_tint": None,
                    "is_gradient": False,
                    "rim_type": "Unknown",
                    "material": "Unknown",
                    "rim_conf": 0.0,
                    "frame_shape": "Other / Unknown",
                    "shape_conf": 0.0,
                    "alternatives": [],
                    "shape_scores": {},
                    "proportions": {"imageBasedEstimateOnly": True},
                })
                continue

            x_min, x_max = int(np.min(xs)), int(np.max(xs))
            y_min, y_max = int(np.min(ys)), int(np.max(ys))
            bbox = (x_min, y_min, max(1, x_max - x_min + 1), max(1, y_max - y_min + 1))

            color_name, color_family, color_conf, sec_color, finish, is_metallic = _classify_color_rich(bgr, fg_mask)
            rim_type, material, rim_conf, rim_cues = _analyze_rim_and_material(bgr, fg_mask, bbox)
            det_shape, shape_conf, alts, shape_scores, proportions = _classify_frame_shape(
                closed_mask, bbox, rim_type, rim_cues
            )
            lens_tint, is_gradient = (
                _analyze_sunglasses_lens_tint(bgr, bbox) if is_sunglasses else (None, False)
            )
            if not clarity_ok:
                shape_conf = min(shape_conf, 0.42)
                color_conf = min(color_conf, 0.42)

            view_results.append({
                "viewIndex": idx,
                "resolution": f"{w}x{h}",
                "laplacianSharpness": round(laplacian_var, 1),
                "isClaritySufficient": clarity_ok,
                "hasTransparentBackground": has_alpha,
                "color": color_name,
                "color_family": color_family,
                "color_conf": color_conf,
                "secondary_color": sec_color,
                "color_finish": finish,
                "is_metallic": is_metallic,
                "lens_tint": lens_tint,
                "is_gradient": is_gradient,
                "rim_type": rim_type,
                "material": material,
                "rim_conf": rim_conf,
                "frame_shape": det_shape,
                "shape_conf": shape_conf,
                "alternatives": alts,
                "shape_scores": shape_scores,
                "proportions": proportions,
            })

        if not view_results:
            return {
                "success": False,
                "error": "Could not decode uploaded image(s) for analysis.",
            }

        primary = view_results[0]

        color_votes: Counter[Tuple[str, str]] = Counter()
        for i, v in enumerate(view_results):
            if v["color"] != "Unknown":
                color_votes[(v["color"], v["color_family"])] += (2 if i == 0 else 1)
        if color_votes:
            final_color, final_color_family = color_votes.most_common(1)[0][0]
            color_conf = max(v["color_conf"] for v in view_results)
        else:
            final_color, final_color_family, color_conf = "Unknown", "Classic", 0.0

        rim_votes = Counter(v["rim_type"] for v in view_results if v["rim_type"] != "Unknown")
        mat_votes = Counter(v["material"] for v in view_results if v["material"] != "Unknown")
        final_rim = rim_votes.most_common(1)[0][0] if rim_votes else "Unknown"
        final_material = mat_votes.most_common(1)[0][0] if mat_votes else "Unknown"

        detected_frame_shape = primary["frame_shape"]
        shape_conf = primary["shape_conf"]
        alternatives = primary.get("alternatives", [])
        if detected_frame_shape == "Other / Unknown":
            for v in view_results[1:]:
                if v["frame_shape"] != "Other / Unknown":
                    detected_frame_shape = v["frame_shape"]
                    shape_conf = v["shape_conf"]
                    alternatives = v.get("alternatives", [])
                    break

        primary_clarity_ok = bool(primary.get("isClaritySufficient", True))
        needs_review = (
            not primary_clarity_ok
            or detected_frame_shape == "Other / Unknown"
            or shape_conf < 0.55
        )

        if final_rim == "Rimless":
            style = "Minimal"
        elif final_material == "Titanium":
            style = "Minimal" if final_rim != "Full-Rim" else "Modern"
        elif final_material == "Acetate" and final_color_family in ("Black", "Tortoise"):
            style = "Bold" if detected_frame_shape in ("Wayfarer", "Square", "Cat-Eye", "Geometric") else "Classic"
        elif final_material == "Metal":
            style = "Professional" if detected_frame_shape in ("Rectangle", "Oval", "Browline") else "Modern"
        else:
            style = "Classic"

        frame_label = (
            detected_frame_shape
            if detected_frame_shape != "Other / Unknown"
            else ((frame_shape or "").strip() or "Eyewear")
        )
        design_category = " ".join(
            part for part in [
                final_rim if final_rim != "Unknown" else "",
                final_material if final_material != "Unknown" else "",
                f"{frame_label} Frame",
            ] if part
        ).strip()

        brand_prefix = f"{brand.strip()} " if brand and brand.strip() else ""
        color_prefix = f"{final_color} " if final_color != "Unknown" else ""
        rim_suffix = f" {final_rim}" if final_rim == "Rimless" else ""
        noun = "Sunglasses" if is_sunglasses else "Frame"
        suggested_name = f"{brand_prefix}{color_prefix}{frame_label}{rim_suffix} {noun}".strip()

        desc_parts = [f"{frame_label} {'sunglasses' if is_sunglasses else 'spectacle frame'}"]
        if final_color != "Unknown":
            sec_note = f" with {primary.get('secondary_color').lower()} accents" if primary.get("secondary_color") else ""
            desc_parts.append(f"in a {final_color.lower()} finish{sec_note}")
        if final_rim != "Unknown" or final_material != "Unknown":
            rim_mat = " ".join(p.lower() for p in [final_rim, final_material] if p != "Unknown")
            desc_parts.append(f"featuring {rim_mat} construction")
        if is_sunglasses and primary.get("lens_tint"):
            desc_parts.append(f"and {primary['lens_tint'].lower()} lenses")
        view_note = (
            f" Visually analyzed across {len(view_results)} product views."
            if len(view_results) > 1
            else ""
        )
        suggested_description = (
            " ".join(desc_parts).strip()
            + f".{view_note} Optical prescription, UV, and lens coatings are not inferred from product images."
        )

        warnings: List[str] = []
        if not primary_clarity_ok:
            warnings.append(
                "Uploaded primary image has insufficient clarity or contrast for confident frame shape detection."
            )
        if detected_frame_shape == "Other / Unknown" or needs_review:
            warnings.append(
                "Frame shape prediction needs Admin review; alternative shapes are provided below."
            )
        if final_color == "Unknown":
            warnings.append("Frame colour is ambiguous in the uploaded image — please review or edit manually.")
        if final_material == "Unknown":
            warnings.append("Frame material appearance could not be clearly determined.")

        return {
            "success": True,
            "category": "Sunglasses" if is_sunglasses else "Normal Glasses",
            "viewsAnalyzed": len(view_results),
            "isClaritySufficient": primary_clarity_ok,
            "laplacianSharpness": primary.get("laplacianSharpness", 0.0),
            "resolution": primary.get("resolution", ""),
            "frameShapeSelected": frame_shape or None,
            "detectedFrameShape": detected_frame_shape,
            "frameShapeConfidence": shape_conf,
            "needsReview": needs_review,
            "alternativeShapes": alternatives,
            "shapeScores": primary.get("shape_scores", {}),
            "color": final_color,
            "secondaryColor": primary.get("secondary_color"),
            "colorFamily": final_color_family,
            "colorFinish": primary.get("color_finish", "Unknown"),
            "isMetallic": bool(primary.get("is_metallic", False)),
            "colorConfidence": color_conf,
            "material": final_material,
            "materialConfidence": primary.get("rim_conf", 0.0),
            "rimType": final_rim,
            "style": style,
            "lensTint": primary.get("lens_tint"),
            "isGradientLens": bool(primary.get("is_gradient", False)),
            "designCategory": design_category,
            "visualProportions": primary["proportions"],
            "hasTransparentBackground": primary["hasTransparentBackground"],
            "suggestedName": suggested_name,
            "suggestedDescription": suggested_description,
            "warnings": warnings,
            "notice": "Visual attributes estimated from product photo(s). Prescription power, UV, and lens coatings are never inferred from appearance.",
        }


frame_visual_analyzer = FrameVisualAnalyzer()
LensVisualAnalyzer = FrameVisualAnalyzer
lens_visual_analyzer = frame_visual_analyzer
