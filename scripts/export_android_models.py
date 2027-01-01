"""
Export AI Spectacle Advisor trained models & knowledge base for offline Android execution.

Outputs saved to android/app/src/main/assets/models/:
  1. frame_shape_forest.json   - Lossless decision-tree export of the trained
                                 RandomForestClassifier + ExtraTreesClassifier
                                 from ai/lens_analysis/shape_model.joblib.
  2. recommendation_rules.json - Exact face-shape, undertone, eyebrow rules & weights.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, List

import joblib
import numpy as np

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from ai.lens_analysis.analyzer import SHAPE_FEATURE_KEYS
from ai.recommendation.knowledge_base import (
    DEFAULT_RECOMMENDATION_WEIGHTS,
    EYEBROW_RULES,
    FACE_SHAPE_RULES,
    UNDERTONE_COLOR_RULES,
)

MODEL_PATH = os.path.join(ROOT_DIR, "ai", "lens_analysis", "shape_model.joblib")
OUT_DIR = os.path.join(ROOT_DIR, "android", "app", "src", "main", "assets", "models")


def _export_tree(est: Any) -> Dict[str, Any]:
    tree = est.tree_
    return {
        "feature": tree.feature.tolist(),
        "threshold": [round(float(v), 6) for v in tree.threshold.tolist()],
        "children_left": tree.children_left.tolist(),
        "children_right": tree.children_right.tolist(),
        # For leaf nodes only, store compact normalized probabilities
        "value": [
            [round(float(p), 5) for p in (v[0] / max(1e-9, float(np.sum(v[0]))))]
            for v in tree.value
        ],
    }


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)

    # 1. Export recommendation rules
    rules_path = os.path.join(OUT_DIR, "recommendation_rules.json")
    rules_payload = {
        "version": "1.0.0",
        "weights": DEFAULT_RECOMMENDATION_WEIGHTS,
        "faceShapeRules": FACE_SHAPE_RULES,
        "undertoneColorRules": UNDERTONE_COLOR_RULES,
        "eyebrowRules": EYEBROW_RULES,
    }
    with open(rules_path, "w", encoding="utf-8") as fp:
        json.dump(rules_payload, fp, indent=2)
    print(f"Exported recommendation rules -> {rules_path} ({os.path.getsize(rules_path)} bytes)")

    # 2. Export trained RF + ET forest ensemble from shape_model.joblib
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(f"Missing trained model: {MODEL_PATH}")

    bundle = joblib.load(MODEL_PATH)
    voting = bundle["model"]
    classes: List[str] = [str(c) for c in voting.classes_]

    # Extract RandomForest and ExtraTrees sub-estimators (HistGradientBoosting
    # remains in Python backend until converted via ONNX/LiteRT).
    trees: List[Dict[str, Any]] = []
    exported_estimators: List[str] = []
    for name, est in voting.named_estimators_.items():
        if name in ("rf", "et") and hasattr(est, "estimators_"):
            exported_estimators.append(f"{name}:{len(est.estimators_)}")
            for sub in est.estimators_:
                trees.append(_export_tree(sub))

    forest_payload = {
        "version": "1.0.0",
        "sourceModel": "ai/lens_analysis/shape_model.joblib",
        "exportedEstimators": exported_estimators,
        "notExportedEstimators": ["hgb (HistGradientBoostingClassifier - backend only)"],
        "featureKeys": list(SHAPE_FEATURE_KEYS),
        "classes": classes,
        "numTrees": len(trees),
        "trees": trees,
    }

    forest_path = os.path.join(OUT_DIR, "frame_shape_forest.json")
    with open(forest_path, "w", encoding="utf-8") as fp:
        json.dump(forest_payload, fp, separators=(",", ":"))
    size_bytes = os.path.getsize(forest_path)
    print(f"Exported {len(trees)} trees ({exported_estimators}) -> {forest_path} ({size_bytes} bytes)")

    # Quick internal parity check on a synthetic zero-safe feature vector
    rf = voting.named_estimators_["rf"]
    et = voting.named_estimators_["et"]
    rng = np.random.default_rng(7)
    sample = rng.uniform(0.0, 1.0, size=(1, len(SHAPE_FEATURE_KEYS))).astype(np.float32)
    sk_probs = 0.5 * (rf.predict_proba(sample)[0] + et.predict_proba(sample)[0])

    # Run exported tree traversal in Python to verify exact JSON fidelity
    js_probs = np.zeros(len(classes), dtype=np.float64)
    for t in trees:
        node = 0
        feats = t["feature"]
        thresh = t["threshold"]
        left = t["children_left"]
        right = t["children_right"]
        while left[node] != -1:
            f_idx = feats[node]
            if float(sample[0, f_idx]) <= thresh[node]:
                node = left[node]
            else:
                node = right[node]
        js_probs += np.array(t["value"][node], dtype=np.float64)
    js_probs /= len(trees)

    max_diff = float(np.max(np.abs(sk_probs - js_probs)))
    print(f"Export parity check (sklearn RF+ET vs JSON forest) max probability diff: {max_diff:.6f}")
    assert max_diff < 0.002, f"Parity diff too large: {max_diff}"


if __name__ == "__main__":
    main()
