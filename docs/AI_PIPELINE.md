# AI & Computer Vision Processing Pipeline

The AI Spectacle Advisor pipeline operates across 10 sequential execution stages:

```
Image Input
  ↓
Stage 1: Photo Quality Analysis (Resolution, Brightness, Blur, Face Size)
  ↓
Stage 2: Face Detection & Orientation (Bounding Box, Center, Yaw/Pitch/Roll)
  ↓
Stage 3: Facial Landmark Detection (MediaPipe 468/478 Landmark Coordinates)
  ↓
Stage 4: Face Shape Classification (Multi-ratio scoring: Oval, Round, Square, etc.)
  ↓
Stage 5: Eyebrow Shape & Arch Analysis (Thickness, Curve, Angle, Symmetry)
  ↓
Stage 6: Eye Distance & Proportions (Interpupillary Distance & Facial Ratios)
  ↓
Stage 7: Skin Tone & Undertone Estimation (CIELAB, YCrCb, HSV Color Spaces)
  ↓
Stage 8: Facial Contrast Scoring (Luminance Variance: Skin vs Hair/Brows)
  ↓
Stage 9: Frame Size Category Estimation (Small, Medium, Large)
  ↓
Stage 10: Recommendation Scoring & Explanation Engine
```

## Upgrading or Replacing AI Subsystems
All AI models implement clean interfaces in `ai/`. To replace a module (e.g. replacing MediaPipe face shape classifier with a custom PyTorch ONNX model):
1. Subclass `BaseFaceShapeClassifier` in `ai/face_shape/classifier.py`.
2. Implement `classify(landmarks, image)`.
3. Instantiate your new class in `ai/pipeline/orchestrator.py`.
