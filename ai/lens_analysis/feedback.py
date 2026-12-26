"""
Evaluation Feedback Logger for Admin Frame Shape Corrections.

Stores Admin corrections (original AI prediction vs Admin-confirmed Frame Shape)
as labelled JSONL evaluation records for future offline model evaluation,
without automatically altering any model weights.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from backend.app.core.config import settings


def log_frame_shape_correction(
    frame_id: str,
    original_ai_prediction: str,
    admin_confirmed_shape: str,
    verification_status: str,
    image_url: Optional[str] = None,
    visual_proportions: Optional[Dict[str, Any]] = None,
) -> Optional[str]:
    """Append a labelled evaluation record when Admin saves or corrects a Frame Shape."""
    if not original_ai_prediction or not admin_confirmed_shape:
        return None
    try:
        eval_dir = os.path.join(settings.STORAGE_DIR, "evaluation_examples")
        os.makedirs(eval_dir, exist_ok=True)
        log_path = os.path.join(eval_dir, "frame_shape_corrections.jsonl")
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "frameId": frame_id,
            "originalAiPrediction": original_ai_prediction,
            "adminConfirmedShape": admin_confirmed_shape,
            "wasCorrected": original_ai_prediction.strip().lower() != admin_confirmed_shape.strip().lower(),
            "verificationStatus": verification_status,
            "imageUrl": image_url,
            "visualProportions": visual_proportions or {},
        }
        with open(log_path, "a", encoding="utf-8") as fp:
            fp.write(json.dumps(record) + "\n")
        return log_path
    except Exception:
        return None
