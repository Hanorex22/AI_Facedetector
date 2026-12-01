# AI Spectacle Advisor — Architecture Guide

## Overview
AI Spectacle Advisor is built using a clean, decoupled, modular architecture designed for high throughput computer vision analysis, deterministic recommendation engines, and seamless virtual spectacle try-on experiences.

```
frontend/        -> Next.js 14, React, Tailwind CSS, TypeScript, WebGL/Canvas Try-On
backend/         -> FastAPI, Pydantic, SQLAlchemy Async ORM, Redis Cache, Security
ai/              -> Computer Vision & AI Subsystems (Landmarks, Shape, Tone, Rules)
database/        -> PostgreSQL Database Schemas, Migrations & Seeds
storage/         -> Storage Abstraction Provider (Local Filesystem & AWS S3 / MinIO)
docs/            -> Technical Specs & Developer Guides
docker/          -> Multi-stage Container Configurations & Docker Compose
```

## Key Architectural Principles
1. **Separation of Concerns**: Business logic and computer vision algorithms are completely decoupled from FastAPI route handlers.
2. **Modular AI Contracts**: AI models inherit from explicit Abstract Base Classes (`BaseFaceDetector`, `BaseLandmarkDetector`, `BaseFaceShapeClassifier`).
3. **Pluggable AI Upgrades**: Replacing MediaPipe or OpenCV with custom ONNX or PyTorch models requires zero changes to backend route layers.
4. **Privacy First**: Sensitive raw face images are temporarily stored in volatile memory/ephemeral storage with automatic cleanup policies.
