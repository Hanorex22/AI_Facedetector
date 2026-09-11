# AI & Computer Vision Processing Pipeline

The platform uses a 10-stage deterministic computer vision pipeline:

```
Input Image (Upload or Camera)
        ↓
1. Photo Quality Assessment
   - Resolution check (min 240x240)
   - Luminance verification (mean brightness between 45 and 220)
   - Laplacian blur sharpness variance (min 45.0)
   - Pose angle limits (Yaw ≤ 25°, Pitch ≤ 25°, Roll ≤ 20°)
        ↓
2. Face Detection
   - Bounding box extraction
   - Face count validation (reject multi-face or zero-face)
   - Head rotation angles (yaw, pitch, roll)
        ↓
3. Facial Landmark Detection (MediaPipe / Anthropometric Mesh)
   - 468/478 normalized 3D anatomical points:
     • Forehead top (10), Chin tip (152)
     • Left cheek (234), Right cheek (454)
     • Left temple (67), Right temple (297)
     • Left jaw angle (172), Right jaw angle (397)
     • Nose bridge (168, 6), Subnasale (2)
     • Left eye center (468), Right eye center (473)
     • Eyebrows (Left: 70..107, Right: 336..300)
        ↓
4. Geometric Face Shape Classification
   - Face Length ($L$) = distance(10, 152)
   - Cheekbone Width ($W_{cheek}$) = distance(234, 454)
   - Forehead Width ($W_{forehead}$) = distance(67, 297)
   - Jaw Width ($W_{jaw}$) = distance(172, 397)
   - Elongation Ratio = $L / W_{cheek}$
   - Width Ratios: $W_{forehead} / W_{cheek}$, $W_{jaw} / W_{cheek}$, $W_{jaw} / W_{forehead}$
   - Shapes: ROUND, OVAL, SQUARE, RECTANGLE/OBLONG, HEART, DIAMOND, TRIANGLE
        ↓
5. Eyebrow Morphology
   - Curvature arch ratio (Straight, Soft arch, High arch, Low arch)
   - Thickness relative to eye height (Thin, Medium, Thick)
   - Left/right symmetry check
        ↓
6. Eye Spacing & Alignment
   - Intercanthal ratio (Close-set, Balanced, Wide-set)
   - Estimated Pupillary Distance in mm (Approximate aesthetic sizing)
   - Horizontal eye tilt
        ↓
7. Classical Facial Proportions
   - Rule of Thirds (Upper, Middle, Lower face heights)
   - Golden Ratio deviation
        ↓
8. CIELAB Skin Colorimetry
   - Landmark-guided cheek and forehead skin patch sampling (excluding glare/lips/eyes)
   - Conversion to CIELAB space ($L^*, a^*, b^*$)
   - Individual Typology Angle ($ITA = \arctan((L^* - 50) / b^*) \times (180 / \pi)$)
   - Tone: Fair, Light, Medium, Tan, Deep
   - Undertone: Warm (golden/yellow dominant), Cool (pink/blue dominant), Neutral
        ↓
9. Facial Contrast Analysis
   - Difference in luminance between skin and eyebrows/hair
   - Categorized into LOW, MEDIUM, HIGH contrast
        ↓
10. Optical Frame Size Estimation
    - Small (Petite: 47-50mm lens width)
    - Medium (Standard: 51-53mm lens width)
    - Large (Broad: 54-58mm lens width)
```

## Upgrading or Replacing Models

To replace the face detector or landmark extractor:
1. Implement `BaseFaceDetector` in `ai/face_detection/detector.py` or `BaseLandmarkDetector` in `ai/landmarks/detector.py`.
2. Update the default factory parameter in `AnalysisPipeline.__init__` in `ai/pipeline/orchestrator.py`.
3. Run `backend/venv/bin/pytest backend/tests/test_ai_pipeline.py` to verify compatibility.
