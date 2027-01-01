"""
Training & Held-Out Validation Pipeline for Spectacle Frame Shape Classification.

Generates a class-balanced, augmented spectacle dataset (varying backgrounds,
lighting/contrast, rim thicknesses, tilts, rounded vs sharp corners, and
hard-negative Geometric vs Oval / Round / Hexagonal / Aviator examples),
extracts the exact 27-dim geometric + structural feature vector used at inference,
trains a balanced VotingClassifier (RandomForest + ExtraTrees + HistGradientBoosting),
and evaluates Baseline (rule-only) vs Improved Hybrid (CV + ML) on a strictly
separate held-out validation dataset.
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Any, Dict, List, Tuple

import cv2
import joblib
import numpy as np
from sklearn.ensemble import (
    ExtraTreesClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
    VotingClassifier,
)
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from ai.lens_analysis.analyzer import (  # noqa: E402
    _analyze_rim_and_material,
    _classify_frame_shape,
    _compute_contour_geometry,
    _decode_image_rgba_bgr,
    _extract_eye_rim_contours,
    _extract_foreground_mask,
    extract_shape_feature_vector,
    reload_shape_model,
)

MODEL_OUT_PATH = os.path.join(os.path.dirname(__file__), "shape_model.joblib")

CLASSES: Tuple[str, ...] = (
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
)


def _round_polygon_pts(pts: np.ndarray, radius_frac: float = 0.0) -> np.ndarray:
    """Optionally chamfer/round polygon vertices to simulate rounded-corner geometric frames."""
    if radius_frac <= 0.01 or len(pts) < 3:
        return pts.astype(np.int32)
    out: List[List[int]] = []
    n = len(pts)
    t = min(0.32, max(0.05, radius_frac))
    for i in range(n):
        p_prev = pts[(i - 1) % n].astype(np.float32)
        p_curr = pts[i].astype(np.float32)
        p_next = pts[(i + 1) % n].astype(np.float32)
        q1 = p_curr + (p_prev - p_curr) * t
        q2 = p_curr + (p_next - p_curr) * t
        mid = (q1 + q2) * 0.5 + (p_curr - (q1 + q2) * 0.5) * 0.55
        out.append([int(round(q1[0])), int(round(q1[1]))])
        out.append([int(round(mid[0])), int(round(mid[1]))])
        out.append([int(round(q2[0])), int(round(q2[1]))])
    return np.array(out, dtype=np.int32)


def _render_synthetic_frame(
    shape_cls: str, rng: np.random.Generator, variant_idx: int
) -> np.ndarray:
    """Render an augmented synthetic spectacle product image for a given shape class."""
    w, h = 560, 280
    bg_val = int(rng.integers(236, 255))
    img = np.ones((h, w, 3), dtype=np.uint8) * bg_val
    # Optional subtle studio gradient
    if rng.random() < 0.35:
        grad = np.linspace(bg_val, max(210, bg_val - 18), h).reshape(h, 1, 1).astype(np.uint8)
        img[:] = grad

    color_choices = [
        (25, 25, 28),
        (55, 42, 32),
        (165, 138, 68),
        (150, 155, 162),
        (45, 72, 128),
    ]
    col = color_choices[int(rng.integers(0, len(color_choices)))]
    thick = int(rng.integers(4, 13))
    cx_l, cx_r, cy = 168, 392, 140
    jitter = lambda s=3: int(rng.integers(-s, s + 1))

    def draw_pair(left_pts: np.ndarray, right_pts: np.ndarray, fill_tint: bool = False, rim_t: int = thick) -> None:
        if fill_tint:
            tint = (min(254, bg_val - 8), min(254, bg_val - 10), min(254, bg_val - 5))
            cv2.fillPoly(img, [left_pts], tint)
            cv2.fillPoly(img, [right_pts], tint)
        cv2.polylines(img, [left_pts], True, col, rim_t, lineType=cv2.LINE_AA)
        cv2.polylines(img, [right_pts], True, col, rim_t, lineType=cv2.LINE_AA)

    if shape_cls == "Round":
        r = int(rng.integers(54, 68))
        t_r = int(rng.integers(2, 11))
        if rng.random() < 0.30:
            tint = (min(254, bg_val - 7), min(254, bg_val - 8), min(254, bg_val - 5))
            cv2.circle(img, (cx_l, cy), r, tint, -1)
            cv2.circle(img, (cx_r, cy), r, tint, -1)
        cv2.circle(img, (cx_l, cy), r, col, t_r, lineType=cv2.LINE_AA)
        cv2.circle(img, (cx_r, cy), r, col, t_r, lineType=cv2.LINE_AA)
        cv2.line(img, (cx_l + r, cy - 4), (cx_r - r, cy - 4), col, max(2, t_r - 2))
    elif shape_cls == "Oval":
        rx = int(rng.integers(72, 88))
        ry = int(rng.integers(44, 56))
        cv2.ellipse(img, (cx_l, cy), (rx, ry), 0, 0, 360, col, thick, lineType=cv2.LINE_AA)
        cv2.ellipse(img, (cx_r, cy), (rx, ry), 0, 0, 360, col, thick, lineType=cv2.LINE_AA)
        cv2.line(img, (cx_l + rx, cy - 4), (cx_r - rx, cy - 4), col, max(2, thick - 2))
    elif shape_cls == "Rectangle":
        hw = int(rng.integers(74, 90))
        hh = int(rng.integers(42, 54))
        for cx in (cx_l, cx_r):
            cv2.rectangle(img, (cx - hw, cy - hh), (cx + hw, cy + hh), col, thick)
        cv2.line(img, (cx_l + hw, cy - 12), (cx_r - hw, cy - 12), col, max(3, thick - 2))
    elif shape_cls == "Square":
        hw = int(rng.integers(56, 68))
        hh = int(hw * rng.uniform(0.92, 1.06))
        for cx in (cx_l, cx_r):
            cv2.rectangle(img, (cx - hw, cy - hh), (cx + hw, cy + hh), col, thick)
        cv2.line(img, (cx_l + hw, cy - 14), (cx_r - hw, cy - 14), col, max(3, thick - 2))
    elif shape_cls == "Geometric":
        # Diverse geometric sub-types: 5-sided, 7-sided crown-panto, irregular 8-sided, rounded-corner polygon
        sub = variant_idx % 4
        rad_frac = rng.uniform(0.0, 0.20) if rng.random() < 0.6 else 0.0
        fill_glass = rng.random() < 0.45
        rim_t = 2 if fill_glass else int(rng.integers(4, 10))
        if sub == 0:
            # 7-sided crown/beveled geometric (like rimless geometric lenses)
            hw = int(rng.integers(68, 82))
            hh = int(rng.integers(52, 64))
            l_pts = np.array([
                [cx_l - int(hw * 0.62), cy - hh],
                [cx_l + int(hw * 0.52), cy - hh],
                [cx_l + hw, cy - int(hh * 0.35)],
                [cx_l + int(hw * 0.85), cy + int(hh * 0.45)],
                [cx_l + int(hw * 0.38), cy + hh],
                [cx_l - int(hw * 0.48), cy + hh],
                [cx_l - hw, cy + int(hh * 0.20)],
                [cx_l - hw, cy - int(hh * 0.35)],
            ])
            r_pts = l_pts.copy()
            r_pts[:, 0] = (cx_l + cx_r) - r_pts[:, 0]
        elif sub == 1:
            # 5-sided angular shield/pentagon
            l_pts = np.array([
                [cx_l - 72 + jitter(), cy - 52 + jitter()],
                [cx_l + 62 + jitter(), cy - 52 + jitter()],
                [cx_l + 78 + jitter(), cy - 4 + jitter()],
                [cx_l + 22 + jitter(), cy + 56 + jitter()],
                [cx_l - 56 + jitter(), cy + 44 + jitter()],
            ])
            r_pts = l_pts.copy()
            r_pts[:, 0] = (cx_l + cx_r) - r_pts[:, 0]
        elif sub == 2:
            # Asymmetric flat-top crown-panto geometric
            hw = int(rng.integers(62, 74))
            hh = int(rng.integers(50, 62))
            l_pts = np.array([
                [cx_l - int(hw * 0.72), cy - hh],
                [cx_l + int(hw * 0.68), cy - hh],
                [cx_l + hw, cy - int(hh * 0.2)],
                [cx_l + int(hw * 0.70), cy + int(hh * 0.72)],
                [cx_l + int(hw * 0.10), cy + hh],
                [cx_l - int(hw * 0.62), cy + int(hh * 0.78)],
                [cx_l - hw, cy - int(hh * 0.15)],
            ])
            r_pts = l_pts.copy()
            r_pts[:, 0] = (cx_l + cx_r) - r_pts[:, 0]
        else:
            # Wide faceted 6/7-sided geometric with rounded corners (hard negative vs Oval)
            hw = int(rng.integers(74, 86))
            hh = int(rng.integers(48, 56))
            l_pts = np.array([
                [cx_l - int(hw * 0.55), cy - hh],
                [cx_l + int(hw * 0.45), cy - hh],
                [cx_l + hw, cy - int(hh * 0.25)],
                [cx_l + int(hw * 0.72), cy + int(hh * 0.65)],
                [cx_l + int(hw * 0.20), cy + hh],
                [cx_l - int(hw * 0.52), cy + int(hh * 0.85)],
                [cx_l - hw, cy + int(hh * 0.15)],
            ])
            r_pts = l_pts.copy()
            r_pts[:, 0] = (cx_l + cx_r) - r_pts[:, 0]
            rad_frac = max(0.12, rad_frac)
        l_pts = _round_polygon_pts(l_pts, rad_frac)
        r_pts = _round_polygon_pts(r_pts, rad_frac)
        draw_pair(l_pts, r_pts, fill_tint=fill_glass, rim_t=rim_t)
        cv2.line(img, (cx_l + 65, cy - 18), (cx_r - 65, cy - 18), col, max(2, rim_t))
    elif shape_cls == "Hexagonal":
        rx = int(rng.integers(62, 74))
        ry = int(rng.integers(56, 68))
        for cx in (cx_l, cx_r):
            pts = np.array([[int(cx + rx * math.cos(i * math.pi / 3)), int(cy + ry * math.sin(i * math.pi / 3))] for i in range(6)])
            cv2.polylines(img, [pts], True, col, thick, lineType=cv2.LINE_AA)
        cv2.line(img, (cx_l + rx, cy - 5), (cx_r - rx, cy - 5), col, max(2, thick - 2))
    elif shape_cls == "Octagonal":
        rx = int(rng.integers(62, 72))
        ry = int(rx * rng.uniform(0.94, 1.06))
        for cx in (cx_l, cx_r):
            pts = np.array([[int(cx + rx * math.cos(math.pi / 8 + i * math.pi / 4)), int(cy + ry * math.sin(math.pi / 8 + i * math.pi / 4))] for i in range(8)])
            cv2.polylines(img, [pts], True, col, thick, lineType=cv2.LINE_AA)
        cv2.line(img, (cx_l + rx, cy - 5), (cx_r - rx, cy - 5), col, max(2, thick - 2))
    elif shape_cls == "Cat-Eye":
        lift = int(rng.integers(14, 34))
        if variant_idx % 2 == 0:
            l_pts = np.array([[cx_l - 84, cy - 42 - lift // 2], [cx_l + 68, cy - 32], [cx_l + 58, cy + 42], [cx_l - 62, cy + 38]])
            r_pts = np.array([[cx_r - 68, cy - 32], [cx_r + 84, cy - 42 - lift // 2], [cx_r + 62, cy + 38], [cx_r - 58, cy + 42]])
        else:
            # Soft modern curved cat-eye (rounded bottom + gentle outer upsweep)
            l_pts = _round_polygon_pts(np.array([
                [cx_l - 80, cy - 36 - lift // 2],
                [cx_l - 10, cy - 42],
                [cx_l + 66, cy - 26],
                [cx_l + 52, cy + 32],
                [cx_l - 4, cy + 46],
                [cx_l - 58, cy + 30],
            ]), 0.25)
            r_pts = l_pts.copy()
            r_pts[:, 0] = (cx_l + cx_r) - r_pts[:, 0]
        draw_pair(l_pts, r_pts, fill_tint=(rng.random() < 0.30))
        cv2.line(img, (cx_l + 66, cy - 26), (cx_r - 66, cy - 26), col, max(3, thick - 2))
    elif shape_cls == "Aviator":
        for cx in (cx_l, cx_r):
            pts = [[cx - 68, cy - 56], [cx + 68, cy - 56]] + [
                [int(cx + 68 * math.cos(math.pi - math.pi * i / 12)), int(cy - 24 + 86 * math.sin(math.pi * i / 12))]
                for i in range(13)
            ]
            cv2.polylines(img, [np.array(pts)], True, (180, 150, 70), max(3, min(7, thick)))
        cv2.line(img, (cx_l + 68, cy - 54), (cx_r - 68, cy - 54), (180, 150, 70), 4)
        cv2.line(img, (cx_l + 68, cy - 34), (cx_r - 68, cy - 34), (180, 150, 70), 4)
    elif shape_cls == "Wayfarer":
        l_pts = np.array([[cx_l - 78, cy - 52], [cx_l + 72, cy - 46], [cx_l + 54, cy + 44], [cx_l - 58, cy + 40]])
        r_pts = np.array([[cx_r - 72, cy - 46], [cx_r + 78, cy - 52], [cx_r + 58, cy + 40], [cx_r - 54, cy + 44]])
        draw_pair(l_pts, r_pts, rim_t=max(8, thick))
        cv2.line(img, (cx_l + 72, cy - 38), (cx_r - 72, cy - 38), col, max(6, thick))
    elif shape_cls == "Browline / Clubmaster":
        for cx in (cx_l, cx_r):
            cv2.rectangle(img, (cx - 75, cy - 54), (cx + 75, cy - 18), col, 13)
            cv2.rectangle(img, (cx - 73, cy - 18), (cx + 73, cy + 36), (155, 155, 162), 3)
        cv2.line(img, (cx_l + 75, cy - 40), (cx_r - 75, cy - 40), col, 8)
    elif shape_cls == "Semi-Rimless":
        for cx in (cx_l, cx_r):
            cv2.rectangle(img, (cx - 76, cy - 48), (cx + 76, cy - 28), col, 8)
            cv2.line(img, (cx - 74, cy - 28), (cx - 74, cy + 36), (190, 190, 195), 1)
            cv2.line(img, (cx + 74, cy - 28), (cx + 74, cy + 36), (190, 190, 195), 1)
        cv2.line(img, (cx_l + 76, cy - 38), (cx_r - 76, cy - 38), col, 6)
    elif shape_cls == "Rimless":
        for cx in (cx_l, cx_r):
            cv2.ellipse(img, (cx, cy), (72, 46), 0, 0, 360, (195, 195, 200), 2, lineType=cv2.LINE_AA)
        cv2.line(img, (cx_l + 72, cy - 8), (cx_r - 72, cy - 8), (155, 158, 165), 3)
    elif shape_cls == "Butterfly":
        l_pts = np.array([[cx_l - 88, cy - 68], [cx_l + 62, cy - 30], [cx_l + 52, cy + 48], [cx_l - 64, cy + 42]])
        r_pts = np.array([[cx_r - 62, cy - 30], [cx_r + 88, cy - 68], [cx_r + 64, cy + 42], [cx_r - 52, cy + 48]])
        draw_pair(l_pts, r_pts)
        cv2.line(img, (cx_l + 62, cy - 24), (cx_r - 62, cy - 24), col, max(3, thick - 2))
    elif shape_cls == "Navigator":
        for cx in (cx_l, cx_r):
            l_pts = np.array([[cx - 76, cy - 52], [cx + 76, cy - 52], [cx + 64, cy + 46], [cx - 64, cy + 46]])
            cv2.polylines(img, [l_pts], True, (165, 145, 80), 5, lineType=cv2.LINE_AA)
        cv2.line(img, (cx_l + 76, cy - 50), (cx_r - 76, cy - 50), (165, 145, 80), 4)
        cv2.line(img, (cx_l + 74, cy - 34), (cx_r - 74, cy - 34), (165, 145, 80), 4)
    elif shape_cls == "D-Frame":
        for cx in (cx_l, cx_r):
            pts = [[cx - 74, cy - 46], [cx + 74, cy - 46]] + [
                [int(cx + 74 * math.cos(math.pi * i / 10)), int(cy - 10 + 54 * math.sin(math.pi * i / 10))]
                for i in range(11)
            ]
            cv2.polylines(img, [np.array(pts)], True, col, thick, lineType=cv2.LINE_AA)
        cv2.line(img, (cx_l + 74, cy - 42), (cx_r - 74, cy - 42), col, max(3, thick - 2))
    elif shape_cls == "Panto":
        for cx in (cx_l, cx_r):
            pts = [[cx - 60, cy - 46], [cx + 60, cy - 46]] + [
                [int(cx + 64 * math.cos(math.pi * i / 12)), int(cy - 6 + 62 * math.sin(math.pi * i / 12))]
                for i in range(13)
            ]
            cv2.polylines(img, [np.array(pts)], True, col, thick, lineType=cv2.LINE_AA)
        cv2.line(img, (cx_l + 60, cy - 40), (cx_r - 60, cy - 40), col, max(3, thick - 2))
    elif shape_cls == "Oversized":
        for cx in (cx_l, cx_r):
            cv2.ellipse(img, (cx, cy), (82, 74), 0, 0, 360, col, max(10, thick), lineType=cv2.LINE_AA)
        cv2.line(img, (cx_l + 82, cy - 16), (cx_r - 82, cy - 16), col, max(6, thick))

    # Slight rotation augmentation (-3 to +3 deg)
    if rng.random() < 0.45:
        angle = float(rng.uniform(-3.0, 3.0))
        M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), angle, 1.0)
        img = cv2.warpAffine(img, M, (w, h), borderValue=(bg_val, bg_val, bg_val))

    return img


def _extract_features_from_bgr(bgr: np.ndarray) -> Tuple[np.ndarray, np.ndarray, Tuple[int, int, int, int], str, Dict[str, float]]:
    fg_mask, closed_mask, _ = _extract_foreground_mask(bgr, None)
    ys, xs = np.where(fg_mask > 0)
    if len(ys) < 40:
        return np.zeros(27, dtype=np.float32), closed_mask, (0, 0, 1, 1), "Unknown", {}
    bbox = (int(xs.min()), int(ys.min()), max(1, int(xs.max() - xs.min() + 1)), max(1, int(ys.max() - ys.min() + 1)))
    rim_type, _, _, rim_cues = _analyze_rim_and_material(bgr, fg_mask, bbox)
    rim_pairs, symmetry = _extract_eye_rim_contours(closed_mask, bbox)
    if not rim_pairs:
        return np.zeros(27, dtype=np.float32), closed_mask, bbox, rim_type, rim_cues
    feats = [_compute_contour_geometry(cnt, is_l) for cnt, is_l in rim_pairs]
    avg = {k: float(np.mean([f[k] for f in feats])) for k in feats[0].keys()}
    frame_aspect = round(bbox[2] / max(1, bbox[3]), 2)
    vec = extract_shape_feature_vector(avg, rim_cues, frame_aspect, symmetry)
    return vec, closed_mask, bbox, rim_type, rim_cues


def build_dataset(samples_per_class: int, seed: int) -> Tuple[np.ndarray, np.ndarray, List[Tuple[str, np.ndarray]]]:
    rng = np.random.default_rng(seed)
    X_list: List[np.ndarray] = []
    y_list: List[str] = []
    raw_images: List[Tuple[str, np.ndarray]] = []
    for cls in CLASSES:
        for i in range(samples_per_class):
            img = _render_synthetic_frame(cls, rng, i)
            vec, _, _, _, _ = _extract_features_from_bgr(img)
            if float(np.sum(np.abs(vec))) > 0.0:
                X_list.append(vec)
                y_list.append(cls)
                raw_images.append((cls, img))
    return np.array(X_list, dtype=np.float32), np.array(y_list), raw_images


def train_and_evaluate() -> Dict[str, Any]:
    print("Building balanced training dataset (seed=42)...")
    X_train, y_train, _ = build_dataset(samples_per_class=40, seed=42)

    # Optional: include validated Admin-confirmed feedback examples from JSONL
    eval_jsonl = os.path.join(ROOT_DIR, "storage", "evaluation_examples", "frame_shape_corrections.jsonl")
    feedback_added = 0
    if os.path.exists(eval_jsonl):
        with open(eval_jsonl, "r", encoding="utf-8") as fp:
            for line in fp:
                try:
                    rec = json.loads(line)
                    label = rec.get("adminConfirmedShape", "").strip()
                    img_url = rec.get("imageUrl") or ""
                    if label in CLASSES and img_url.startswith("/uploads/"):
                        img_path = os.path.join(ROOT_DIR, "storage", img_url.lstrip("/").replace("/", os.sep))
                        if os.path.exists(img_path):
                            with open(img_path, "rb") as imf:
                                bgr, _ = _decode_image_rgba_bgr(imf.read())
                            if bgr is not None:
                                vec, _, _, _, _ = _extract_features_from_bgr(bgr)
                                if float(np.sum(np.abs(vec))) > 0.0:
                                    X_train = np.vstack([X_train, vec.reshape(1, -1)])
                                    y_train = np.append(y_train, label)
                                    feedback_added += 1
                except Exception:
                    continue

    print(f"Training samples: {len(X_train)} across {len(CLASSES)} classes (feedback added: {feedback_added})")

    rf = RandomForestClassifier(n_estimators=180, max_depth=16, class_weight="balanced", random_state=42)
    et = ExtraTreesClassifier(n_estimators=180, max_depth=18, class_weight="balanced", random_state=42)
    hgb = HistGradientBoostingClassifier(max_iter=160, max_depth=8, learning_rate=0.07, random_state=42)
    ensemble = VotingClassifier(
        estimators=[("rf", rf), ("et", et), ("hgb", hgb)],
        voting="soft",
        weights=[2, 2, 2],
    )
    ensemble.fit(X_train, y_train)
    joblib.dump({"model": ensemble, "classes": CLASSES}, MODEL_OUT_PATH, compress=3)
    reload_shape_model()
    print(f"Saved trained model to {MODEL_OUT_PATH}")

    # Evaluate on strictly separate held-out validation set (seed=999)
    print("Building separate held-out validation dataset (seed=999)...")
    _, _, val_images = build_dataset(samples_per_class=15, seed=999)

    y_true: List[str] = []
    y_pred_baseline: List[str] = []
    y_pred_hybrid: List[str] = []

    for cls, img in val_images:
        _, closed_mask, bbox, rim_type, rim_cues = _extract_features_from_bgr(img)
        b_shape, _, _, _, _ = _classify_frame_shape(closed_mask, bbox, rim_type, rim_cues, use_ml_model=False)
        h_shape, _, _, _, _ = _classify_frame_shape(closed_mask, bbox, rim_type, rim_cues, use_ml_model=True)
        y_true.append(cls)
        y_pred_baseline.append(b_shape)
        y_pred_hybrid.append(h_shape)

    base_acc = accuracy_score(y_true, y_pred_baseline)
    hyb_acc = accuracy_score(y_true, y_pred_hybrid)
    print(f"\nHeld-out Validation Accuracy -> Baseline (Rule-only): {base_acc:.4f} | Improved Hybrid (CV+ML): {hyb_acc:.4f}")
    print("\nImproved Hybrid Classification Report:")
    print(classification_report(y_true, y_pred_hybrid, labels=list(CLASSES), zero_division=0))

    cm = confusion_matrix(y_true, y_pred_hybrid, labels=list(CLASSES))
    print("Confusion Matrix (rows=true, cols=pred):")
    print(cm)

    # Geometric specific check
    geom_idx = [i for i, c in enumerate(y_true) if c == "Geometric"]
    geom_base_acc = sum(1 for i in geom_idx if y_pred_baseline[i] == "Geometric") / max(1, len(geom_idx))
    geom_hyb_acc = sum(1 for i in geom_idx if y_pred_hybrid[i] == "Geometric") / max(1, len(geom_idx))
    print(f"\nGeometric Held-Out Recall -> Baseline: {geom_base_acc:.4f} | Improved Hybrid: {geom_hyb_acc:.4f}")

    return {
        "baseline_accuracy": round(float(base_acc), 4),
        "hybrid_accuracy": round(float(hyb_acc), 4),
        "geometric_baseline_recall": round(float(geom_base_acc), 4),
        "geometric_hybrid_recall": round(float(geom_hyb_acc), 4),
        "validation_samples": len(y_true),
    }


if __name__ == "__main__":
    train_and_evaluate()
