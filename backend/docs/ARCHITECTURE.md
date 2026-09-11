# Architecture Design — AI Spectacle Advisor

## System Overview

AI Spectacle Advisor is a modular, production-ready full-stack application designed with clean separation between the user interface, backend REST API, data access repository, computer vision pipeline, and recommendation engine.

```
┌──────────────────────────────────────────────────────────┐
│                   Next.js 14 Frontend                    │
│      React 18 + TypeScript + Tailwind CSS + HTML5 Canvas  │
│  (Scan Page, Analysis Profile, Virtual Try-On, Compare)  │
└────────────────────────────┬─────────────────────────────┘
                             │ REST / JSON (HTTP)
┌────────────────────────────▼─────────────────────────────┐
│                   Python FastAPI Backend                 │
│         Pydantic v2 + Dependency Injection + CORS        │
│    (Routers: Analysis, Frames, Interactions, Admin)      │
└──────────────┬─────────────────────────────┬─────────────┘
               │                             │
┌──────────────▼─────────────┐ ┌─────────────▼─────────────┐
│   Modular AI / CV Layer    │ │   SQLAlchemy Data Layer   │
│  - MediaPipe / OpenCV Face │ │  - Async SQLAlchemy 2.0   │
│  - Landmark Extractor      │ │  - SQLite / PostgreSQL    │
│  - Face Shape Classifier   │ │  - Repository Pattern     │
│  - CIELAB Skin Colorimetry │ │  - 32+ Seeded Frames      │
│  - 7-Factor Recommender    │ └───────────────────────────┘
└────────────────────────────┘
```

## Modular Directory Organization

- `frontend/`: Next.js 14 app router, TypeScript definitions, reusable component system, canvas try-on renderer.
- `backend/`: FastAPI application, Pydantic schemas, dependency injection, repositories, and API controllers.
- `ai/`: Independent AI/CV domain modules. No framework dependencies on FastAPI, allowing models to be unit-tested or swapped independently.
- `database/`: Migrations, table initializers, and rich seed data.
- `storage/`: Storage provider abstraction with local and cloud S3 capability.
- `docker/`: Container definitions for production deployment.

## Extensibility & Model Swapping

Every AI sub-system implements an explicit Abstract Base Class:
- `BaseFaceDetector`: can be implemented via MediaPipe, OpenCV Haar, YOLOv8-face, or AWS Rekognition.
- `BaseLandmarkDetector`: can be replaced by 3D Dense Face Mesh, InsightFace, or Apple Vision Framework.
- `BaseFaceShapeAnalyzer`: calculates scientific anthropometric ratios from landmark points.
- `BaseSkinToneAnalyzer`: implements CIELAB and ITA colorimetric sampling.
- `BaseFrameSizeEstimator`: translates bizygomatic width to optical frame dimensions.
- `FrameRecommendationEngine`: weighted multi-factor heuristic scoring with explainable text generation.
