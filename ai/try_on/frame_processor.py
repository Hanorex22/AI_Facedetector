"""
Spectacle Product Image Processor for Virtual Try-On.

Prepares Admin-uploaded spectacle images into clean transparent RGBA PNG
overlays while preserving:
  - Exact frame silhouette, colour, material sheen, bridge, and temples
  - Original lens tint (critical for Sunglasses) via border-connected
    CIELAB background segmentation
  - Transparent clear lenses for Normal Glasses so the customer's real eyes
    remain clearly visible through the rims
  - Normalized lens-center and nose-bridge anchors computed directly from
    the cropped spectacle geometry so Virtual Try-On aligns the exact
    product onto the customer's eyes and nose bridge
"""

from __future__ import annotations

import io
from typing import Any, Dict, Optional, Tuple

import cv2
import numpy as np
from PIL import Image


def _estimate_border_color_lab(bgr: np.ndarray) -> Tuple[np.ndarray, float]:
    """Sample corner patches in CIELAB space to identify studio backdrop."""
    h, w = bgr.shape[:2]
    b = max(4, min(h, w) // 20)
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)

    corners = np.concatenate([
        lab[:b, :b].reshape(-1, 3),
        lab[:b, -b:].reshape(-1, 3),
        lab[-b:, :b].reshape(-1, 3),
        lab[-b:, -b:].reshape(-1, 3),
    ], axis=0)
    bg_med = np.median(corners, axis=0)
    corner_std = float(np.mean(np.std(corners, axis=0)))
    return bg_med, corner_std


def _flood_fill_border_background(
    bgr: np.ndarray,
    is_sunglasses: bool = False,
) -> Tuple[np.ndarray, np.ndarray, float]:
    """
    Build a binary foreground mask (255 = spectacle, 0 = background).
    Returns (fg_mask, bg_med_lab, bg_thresh).
    """
    h, w = bgr.shape[:2]
    smoothed = cv2.bilateralFilter(bgr, d=5, sigmaColor=28, sigmaSpace=28)
    lab = cv2.cvtColor(smoothed, cv2.COLOR_BGR2LAB).astype(np.float32)
    bg_med, corner_std = _estimate_border_color_lab(smoothed)

    diff = np.linalg.norm(lab - bg_med, axis=2)
    bg_thresh = max(12.0, min(28.0, corner_std * 2.0 + 12.0))
    candidate_bg = (diff <= bg_thresh).astype(np.uint8)

    gray = cv2.cvtColor(smoothed, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(cv2.GaussianBlur(gray, (3, 3), 0), 28, 90)
    edges_d = cv2.dilate(edges, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    walkable_bg = np.where((candidate_bg > 0) & (edges_d == 0), 255, 0).astype(np.uint8)

    # Border-connected background removal
    _, labels = cv2.connectedComponents(walkable_bg, connectivity=8)
    border_labels = set()
    border_labels.update(np.unique(labels[0, :]).tolist())
    border_labels.update(np.unique(labels[h - 1, :]).tolist())
    border_labels.update(np.unique(labels[:, 0]).tolist())
    border_labels.update(np.unique(labels[:, w - 1]).tolist())
    border_labels.discard(0)
    is_bg = np.isin(labels, list(border_labels))

    # Extra soft pass for bright white/light studio backdrops
    if float(bg_med[0]) > 210.0:
        soft_bg = (diff <= (bg_thresh * 1.45)) & (edges_d == 0)
        _, soft_labels = cv2.connectedComponents(soft_bg.astype(np.uint8), connectivity=4)
        soft_border = set()
        soft_border.update(np.unique(soft_labels[0, :]).tolist())
        soft_border.update(np.unique(soft_labels[h - 1, :]).tolist())
        soft_border.update(np.unique(soft_labels[:, 0]).tolist())
        soft_border.update(np.unique(soft_labels[:, w - 1]).tolist())
        soft_border.discard(0)
        is_bg = is_bg | np.isin(soft_labels, list(soft_border))

    fg_mask = np.where(is_bg, 0, 255).astype(np.uint8)

    # Remove faint near-neutral studio backdrop inside CLEAR Normal Glasses lenses
    # (never punch through tinted/dark Sunglasses lenses!)
    if not is_sunglasses and float(bg_med[0]) > 195.0:
        # Low-chroma pixels matching the studio corner color
        chroma = np.sqrt((lab[:, :, 1] - bg_med[1]) ** 2 + (lab[:, :, 2] - bg_med[2]) ** 2)
        clear_lens_px = (diff <= max(16.0, bg_thresh * 1.15)) & (chroma <= 10.0) & (edges == 0)
        num_cl, cl_labels, cl_stats, _ = cv2.connectedComponentsWithStats(
            clear_lens_px.astype(np.uint8), connectivity=4
        )
        # Only clear substantial lens-sized regions (>= 0.8% of image area) so thin white rim highlights stay intact
        min_lens_area = max(120, int(h * w * 0.008))
        for cid in range(1, num_cl):
            area = int(cl_stats[cid, cv2.CC_STAT_AREA])
            if area >= min_lens_area:
                fg_mask[cl_labels == cid] = 0

    # Only clear interior clear-lens regions that are genuinely open white backdrop,
    # keeping delicate 1px rimless edges untouched by skipping MORPH_OPEN.
    c_num, c_labels, c_stats, _ = cv2.connectedComponentsWithStats(fg_mask, connectivity=8)
    if c_num > 1:
        areas = c_stats[1:, cv2.CC_STAT_AREA]
        max_area = int(np.max(areas)) if len(areas) > 0 else 0
        min_keep = max(16, int(max_area * 0.008))
        keep_ids = []
        for idx, a in enumerate(areas):
            cid = idx + 1
            comp_w = int(c_stats[cid, cv2.CC_STAT_WIDTH])
            comp_h = int(c_stats[cid, cv2.CC_STAT_HEIGHT])
            comp_y = int(c_stats[cid, cv2.CC_STAT_TOP])
            is_floor_shadow = (comp_h <= max(4, int(h * 0.02)) and comp_w > int(w * 0.12) and comp_y > int(h * 0.65))
            if a >= min_keep and not is_floor_shadow:
                keep_ids.append(cid)
        if keep_ids:
            fg_mask = np.where(np.isin(c_labels, keep_ids), 255, 0).astype(np.uint8)

    return fg_mask, bg_med, bg_thresh


def _strip_studio_floor_shadow(alpha_mask: np.ndarray) -> np.ndarray:
    """
    Strip thin low-density horizontal shadow streaks clinging to the bottom
    edge of studio product photos so they do not pull the cropped bbox downward.
    """
    h, w = alpha_mask.shape[:2]
    row_cov = np.mean(alpha_mask > 20, axis=1)
    out = alpha_mask.copy()
    # Look only in the bottom 12% for isolated hairline shadow bands separated from the rims
    start = int(h * 0.85)
    for y in range(h - 1, start, -1):
        if row_cov[y] < 0.01:
            continue
        # If this row is very sparse (< 2.5% width) or is disconnected noise, clear it
        if row_cov[y] < 0.025 and y > int(h * 0.92):
            out[y, :] = 0
        else:
            break
    return out


def _rgb_to_hex(rgb: np.ndarray) -> str:
    r = int(np.clip(round(float(rgb[0])), 0, 255))
    g = int(np.clip(round(float(rgb[1])), 0, 255))
    b = int(np.clip(round(float(rgb[2])), 0, 255))
    return f"#{r:02x}{g:02x}{b:02x}"


def _sample_rim_color_hex(rgba: np.ndarray) -> str:
    """Sample dominant visible outer-rim colour directly from the product image."""
    h, w = rgba.shape[:2]
    alpha = rgba[:, :, 3] > 28
    # Prefer outer left/right rim bands (avoiding transparent center)
    band = np.zeros_like(alpha)
    band[:, : int(w * 0.20)] = True
    band[:, int(w * 0.80) :] = True
    pts = rgba[alpha & band][:, :3]
    if len(pts) < 15:
        pts = rgba[alpha][:, :3]
    if len(pts) == 0:
        return "#27272a"
    return _rgb_to_hex(np.median(pts, axis=0))


def _detect_and_separate_baked_temples(
    rgba: np.ndarray,
    is_sunglasses: bool = False,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    Detect inward-pointing rear temple arms photographed *behind* clear lenses
    (common in rimless/semi-rimless studio photos such as FRAME_3E3B0A and
    FRAME_18077F). When detected:
      - Samples the actual product temple colour (e.g., tortoise brown, slate grey)
      - Removes only the inward-crossing rear temple tip pixels from the front
        frame layer so they do not appear floating across the customer's eyes/cheeks
      - Preserves the outer rim contour, hinge lugs, nose bridge, and nose pads
    For opaque/dark Sunglasses or thick acetate frames (like FRAME_667280),
    leaves pixels untouched and samples the rim colour for connected rear temples.
    """
    h, w = rgba.shape[:2]
    out = rgba.copy()
    alpha_mask = (out[:, :, 3] > 28).astype(np.uint8)
    dist = cv2.distanceTransform(alpha_mask, cv2.DIST_L2, 3)

    info: Dict[str, Any] = {
        "hasBakedTemples": False,
        "templeColorHex": _sample_rim_color_hex(out),
        "templeThicknessNorm": 0.045,
        "leftHingeX": 0.05,
        "leftHingeY": 0.29,
        "rightHingeX": 0.95,
        "rightHingeY": 0.29,
    }

    # Estimate hinge Y from upper-outer rim/endpiece bands (y in [12%, 46%])
    def _estimate_hinge(is_left: bool) -> Tuple[float, float]:
        x0, x1 = (0, int(w * 0.14)) if is_left else (int(w * 0.86), w)
        sub = alpha_mask[int(h * 0.12) : int(h * 0.48), x0:x1]
        sub_d = dist[int(h * 0.12) : int(h * 0.48), x0:x1]
        # Prefer thickest lug/hinge region near the outer edge
        thick_mask = sub_d >= max(2.2, float(np.percentile(sub_d[sub > 0], 70)) if np.any(sub > 0) else 2.2)
        ys, xs = np.where(thick_mask)
        if len(ys) < 6:
            ys, xs = np.where(sub > 0)
        if len(ys) < 4:
            return (0.04 if is_left else 0.96), 0.29
        hx = float(x0 + (np.percentile(xs, 18) if is_left else np.percentile(xs, 82))) / w
        hy = float(int(h * 0.12) + np.median(ys)) / h
        return round(float(np.clip(hx, 0.01, 0.16 if is_left else 0.99)), 4), round(float(np.clip(hy, 0.14, 0.50)), 4)

    lhx, lhy = _estimate_hinge(True)
    rhx, rhy = _estimate_hinge(False)
    info["leftHingeX"] = lhx
    info["leftHingeY"] = lhy
    info["rightHingeX"] = rhx
    info["rightHingeY"] = rhy

    # Never strip interior pixels on Sunglasses (could affect tinted lenses)
    if is_sunglasses:
        return out, info

    # Distinguish rimless/thin-wire front frames with thick inward-pointing rear temples:
    # Check the central-interior lens band (avoiding outer rim and nose bridge)
    # In thick acetate frames (FRAME_667280), the *entire* bottom rim is thick too, and
    # the lens interior (x in [11%, 26%], y in [25%, 68%]) is mostly empty.
    # In rimless photos (FRAME_3E3B0A, FRAME_18077F), the interior diagonal band has a
    # thick solid arm while the bottom rim is ultra-thin (<= 2.6px).
    bot_center_l = dist[int(h * 0.82) : int(h * 0.98), int(w * 0.16) : int(w * 0.36)]
    bot_vals = bot_center_l[bot_center_l > 0]
    bot_rim_thickness = float(np.median(bot_vals)) if len(bot_vals) > 0 else 0.0

    # Sample interior arm zones (strictly inside the outer rim curve)
    left_arm_zone = np.zeros((h, w), dtype=bool)
    left_arm_zone[int(h * 0.24) : int(h * 0.78), int(w * 0.09) : int(w * 0.28)] = True
    right_arm_zone = np.zeros((h, w), dtype=bool)
    right_arm_zone[int(h * 0.24) : int(h * 0.78), int(w * 0.72) : int(w * 0.91)] = True

    left_thick = left_arm_zone & (dist >= 3.2)
    right_thick = right_arm_zone & (dist >= 3.2)
    l_cnt = int(np.sum(left_thick))
    r_cnt = int(np.sum(right_thick))

    # Only trigger baked-temple separation when:
    #  1. Both sides show substantial thick diagonal pixels inside the lens zone
    #  2. Bottom rim is noticeably thinner than the interior arm (rimless/thin-wire)
    is_thin_rim_with_baked_temples = (
        l_cnt >= 180
        and r_cnt >= 180
        and bot_rim_thickness <= 3.0
    )

    if not is_thin_rim_with_baked_temples:
        return out, info

    # Sample real product temple color from the detected arm pixels
    arm_rgb = out[left_thick | right_thick][:, :3]
    if len(arm_rgb) >= 20:
        info["templeColorHex"] = _rgb_to_hex(np.median(arm_rgb, axis=0))
    info["hasBakedTemples"] = True
    info["templeThicknessNorm"] = round(
        float(np.clip(np.median(dist[left_thick | right_thick]) * 2.0 / max(1.0, float(h)), 0.032, 0.075)),
        4,
    )

    # Build a removal mask for the inward-angled rear temple arms ONLY
    # Dilate thick interior seeds slightly (by ~3px) to clear anti-aliased fringes
    # while leaving the outer rim edge (x < 7.5% / x > 92.5%) and upper hinge lugs intact.
    seed_mask = np.where(left_thick | right_thick, 255, 0).astype(np.uint8)
    dilated_arm = cv2.dilate(
        seed_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    )

    # Protect outer hinge lug zone around (leftHinge, rightHinge) and top/bottom thin rim edges
    protect = np.zeros((h, w), dtype=bool)
    protect[:, : int(w * 0.075)] = True
    protect[:, int(w * 0.925) :] = True
    protect[: int(h * 0.16), :] = True
    protect[int(h * 0.84) :, :] = True
    # Protect central bridge & nose pads zone
    protect[:, int(w * 0.34) : int(w * 0.66)] = True

    # Small circular guard around each hinge lug so the front connector stays intact
    yy, xx = np.ogrid[:h, :w]
    lug_r = max(14.0, w * 0.030)
    protect |= ((xx - lhx * w) ** 2 + (yy - lhy * h) ** 2) <= (lug_r ** 2)
    protect |= ((xx - rhx * w) ** 2 + (yy - rhy * h) ** 2) <= (lug_r ** 2)

    remove_mask = (dilated_arm > 0) & (~protect)
    # Also remove faint low-alpha temple arm stubs immediately adjacent inside the arm zone
    out[remove_mask, 3] = 0
    return out, info


def compute_tryon_anchors_from_rgba(
    rgba: np.ndarray,
    temple_info: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Compute normalized Try-On alignment anchors directly from the cropped
    spectacle RGBA image:
      - leftLensX, leftLensY
      - rightLensX, rightLensY
      - bridgeX, bridgeY
      - leftHingeX, leftHingeY, rightHingeX, rightHingeY
      - templeColorHex, templeThicknessNorm, hasBakedTemples
      - lensCenterDistNorm (horizontal fraction between left & right lens centers)
      - eyeLineYNorm (vertical fraction where pupils should align)
      - bridgeYNorm (vertical fraction of the nose bridge)
      - aspectRatio (width / height)
    """
    h, w = rgba.shape[:2]
    if h <= 0 or w <= 0:
        return {
            "leftLensX": 0.26,
            "leftLensY": 0.45,
            "rightLensX": 0.74,
            "rightLensY": 0.45,
            "bridgeX": 0.50,
            "bridgeY": 0.36,
            "leftHingeX": 0.04,
            "leftHingeY": 0.29,
            "rightHingeX": 0.96,
            "rightHingeY": 0.29,
            "templeColorHex": "#27272a",
            "templeThicknessNorm": 0.045,
            "hasBakedTemples": False,
            "lensCenterDistNorm": 0.48,
            "eyeLineYNorm": 0.45,
            "bridgeYNorm": 0.36,
            "aspectRatio": 2.7,
        }

    alpha = rgba[:, :, 3] > 28

    # 1. Detect nose bridge in central horizontal band x in [0.43, 0.57]
    bx0, bx1 = int(w * 0.43), max(int(w * 0.43) + 1, int(w * 0.57))
    mid_band = alpha[: int(h * 0.75), bx0:bx1]
    mys, mxs = np.where(mid_band)
    if len(mys) >= 8:
        bridge_y = float(np.median(mys)) / h
        bridge_x = float(bx0 + np.median(mxs)) / w
    else:
        bridge_x = 0.50
        bridge_y = 0.38

    # 2. Estimate left and right lens centers from left/right front regions
    lx0, lx1 = int(w * 0.05), int(w * 0.44)
    rx0, rx1 = int(w * 0.56), int(w * 0.95)

    def _lens_center(x0: int, x1: int, default_x: float) -> Tuple[float, float]:
        sub = alpha[:, x0:x1]
        ys, xs = np.where(sub)
        if len(ys) < 15:
            return default_x, 0.46
        y_top = float(np.percentile(ys, 4))
        y_bot = float(np.percentile(ys, 96))
        cy = (y_top + y_bot) * 0.5 / h
        x_l = float(np.percentile(xs, 10))
        x_r = float(np.percentile(xs, 90))
        cx = (x0 + (x_l + x_r) * 0.5) / w
        return cx, cy

    left_lx, left_ly = _lens_center(lx0, lx1, 0.26)
    right_lx, right_ly = _lens_center(rx0, rx1, 0.74)

    raw_dist = right_lx - left_lx
    if raw_dist < 0.34 or raw_dist > 0.68:
        left_lx, right_lx = 0.26, 0.74
        raw_dist = 0.48

    eye_line_y = float(np.clip((left_ly + right_ly) * 0.5, 0.30, 0.62))
    bridge_y = float(np.clip(bridge_y, 0.18, 0.58))
    bridge_x = float(np.clip((left_lx + right_lx) * 0.5 * 0.7 + bridge_x * 0.3, 0.45, 0.55))

    ti = temple_info or {}
    return {
        "leftLensX": round(left_lx, 4),
        "leftLensY": round(left_ly, 4),
        "rightLensX": round(right_lx, 4),
        "rightLensY": round(right_ly, 4),
        "bridgeX": round(bridge_x, 4),
        "bridgeY": round(bridge_y, 4),
        "leftHingeX": ti.get("leftHingeX", 0.04),
        "leftHingeY": ti.get("leftHingeY", round(min(0.45, eye_line_y * 0.68), 4)),
        "rightHingeX": ti.get("rightHingeX", 0.96),
        "rightHingeY": ti.get("rightHingeY", round(min(0.45, eye_line_y * 0.68), 4)),
        "templeColorHex": ti.get("templeColorHex", _sample_rim_color_hex(rgba)),
        "templeThicknessNorm": ti.get("templeThicknessNorm", 0.045),
        "hasBakedTemples": bool(ti.get("hasBakedTemples", False)),
        "lensCenterDistNorm": round(raw_dist, 4),
        "eyeLineYNorm": round(eye_line_y, 4),
        "bridgeYNorm": round(bridge_y, 4),
        "aspectRatio": round(w / max(1.0, float(h)), 3),
    }


def prepare_uploaded_tryon_png(
    image_path_or_bytes: Any,
    max_width: int = 720,
    category: str = "Normal Glasses",
) -> Tuple[Optional[bytes], Dict[str, Any]]:
    """
    Process an Admin-uploaded spectacle product image into a cropped,
    transparent RGBA PNG overlay without altering frame design, colour,
    proportions, or sunglass lens tint.

    Returns:
        (png_bytes | None, metadata_dict including computed try-on anchors)
    """
    is_sunglasses = "sun" in (category or "").lower()
    meta: Dict[str, Any] = {
        "valid": False,
        "reason": "",
        "isTransparentInput": False,
        "naturalWidth": 0,
        "naturalHeight": 0,
        "croppedWidth": 0,
        "croppedHeight": 0,
        "anchors": {},
    }

    try:
        if isinstance(image_path_or_bytes, (bytes, bytearray)):
            pil_img = Image.open(io.BytesIO(image_path_or_bytes)).convert("RGBA")
        else:
            pil_img = Image.open(str(image_path_or_bytes)).convert("RGBA")
    except Exception as exc:
        meta["reason"] = f"Unable to open product image: {exc}"
        return None, meta

    w, h = pil_img.size
    meta["naturalWidth"] = w
    meta["naturalHeight"] = h
    if w < 40 or h < 20:
        meta["reason"] = "Uploaded product image resolution is too small for try-on."
        return None, meta

    rgba = np.array(pil_img)
    alpha = rgba[:, :, 3]
    transparent_ratio = float(np.mean(alpha < 220))
    opaque_ratio = float(np.mean(alpha >= 24))

    if transparent_ratio > 0.08 and opaque_ratio > 0.008:
        meta["isTransparentInput"] = True
        out_rgba = rgba.copy()
        out_rgba[:, :, 3] = _strip_studio_floor_shadow(out_rgba[:, :, 3])
        mask = out_rgba[:, :, 3] >= 24
    else:
        rgb = rgba[:, :, :3]
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        fg_mask, _, _ = _flood_fill_border_background(bgr, is_sunglasses=is_sunglasses)
        fg_ratio = float(np.mean(fg_mask > 0))

        if fg_ratio < 0.006 or fg_ratio > 0.94:
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            grad = cv2.morphologyEx(
                cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 25, 90),
                cv2.MORPH_CLOSE,
                cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)),
            )
            contours, _ = cv2.findContours(grad, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            edge_mask = np.zeros((h, w), dtype=np.uint8)
            for c in contours:
                if cv2.contourArea(c) > max(40, h * w * 0.003):
                    cv2.drawContours(edge_mask, [c], -1, 255, thickness=-1)
            edge_ratio = float(np.mean(edge_mask > 0))
            if 0.008 <= edge_ratio <= 0.90:
                fg_mask = edge_mask
                fg_ratio = edge_ratio

        if fg_ratio < 0.005:
            meta["reason"] = "Uploaded product image has insufficient foreground contrast for try-on extraction."
            return None, meta

        # Preserve razor-sharp 1px rimless contours; avoid blurring away faint edges
        out_rgba = rgba.copy()
        out_rgba[:, :, 3] = _strip_studio_floor_shadow(fg_mask)
        mask = out_rgba[:, :, 3] >= 24

    ys, xs = np.where(mask)
    if len(ys) < 20:
        meta["reason"] = "Could not isolate visible spectacle boundaries from uploaded product image."
        return None, meta

    y0 = max(0, int(np.min(ys)) - 4)
    y1 = min(h, int(np.max(ys)) + 5)
    x0 = max(0, int(np.min(xs)) - 4)
    x1 = min(w, int(np.max(xs)) + 5)

    cropped_arr = out_rgba[y0:y1, x0:x1]
    cropped = Image.fromarray(cropped_arr, mode="RGBA")
    cw, ch = cropped.size
    if cw < 24 or ch < 10:
        meta["reason"] = "Extracted spectacle region is too small for try-on."
        return None, meta

    if cw > max_width:
        target_h = max(12, int(round(ch * (max_width / float(cw)))))
        cropped = cropped.resize((max_width, target_h), Image.Resampling.LANCZOS)
        cropped_arr = np.array(cropped)

    # Detect hinge attachment points, sample real product temple colour, and
    # separate inward-pointing baked rear temples from the front frame layer.
    cropped_arr, temple_info = _detect_and_separate_baked_temples(
        cropped_arr, is_sunglasses=is_sunglasses
    )
    cropped = Image.fromarray(cropped_arr, mode="RGBA")

    anchors = compute_tryon_anchors_from_rgba(cropped_arr, temple_info=temple_info)

    buf = io.BytesIO()
    cropped.save(buf, format="PNG", optimize=True)
    meta["valid"] = True
    meta["croppedWidth"] = cropped.width
    meta["croppedHeight"] = cropped.height
    meta["anchors"] = anchors
    return buf.getvalue(), meta
