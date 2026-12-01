# AI Spectacle Advisor — REST API Reference v1.0

The AI Spectacle Advisor API provides full access to face quality verification, landmark analysis, skin tone classification, frame recommendation engines, virtual try-on overlay computation, catalog filtering, and administrative management.

Base URL: `http://localhost:8000/api/v1`

---

## 1. Analysis APIs

### `POST /api/v1/analysis`
Executes full 10-stage AI/CV facial analysis pipeline.
- **Request Body**: `multipart/form-data`
  - `file`: Uploaded photo (file)
  - `image_base64`: Camera snapshot (base64 string)
  - `session_id`: Unique guest/customer session ID
  - `preferences`: Optional JSON string of customer style preferences
- **Response**:
```json
{
  "analysisId": "an_9f82d1a...",
  "faceShape": "OVAL",
  "faceShapeConfidence": 0.94,
  "scores": { "oval": 0.94, "square": 0.12, "round": 0.08 },
  "eyebrowProfile": { "shape": "SOFT_ARCH", "thickness": "MEDIUM" },
  "skinTone": "MEDIUM",
  "undertone": "WARM",
  "facialContrast": "MEDIUM",
  "recommendedFrameSize": "MEDIUM",
  "recommendedColors": ["Havana Tortoise", "Warm Gold", "Bronze"],
  "recommendedFrameShapes": ["Wayfarer", "Square", "Round"],
  "topRecommendations": [ ... ]
}
```

### `GET /api/v1/analysis/{analysisId}`
Retrieve stored facial analysis session profile and calculated frame recommendations.

### `DELETE /api/v1/analysis/{analysisId}`
Privacy feature: Purges stored face image and soft-deletes facial session data.

---

## 2. Frames & Catalog APIs

### `GET /api/v1/frames`
Query frames catalog with faceted filters: `shape`, `color_family`, `size`, `brand`, `style`, `min_price`, `max_price`, `sort_by`, `skip`, `limit`.

### `GET /api/v1/frames/{frameId}`
Retrieve single frame specification, dimensions, asset URLs, and AI compatibility profile.

### `GET /api/v1/categories`
Returns distinct values for shapes, colors, sizes, brands, materials, and styles for UI filters.

---

## 3. Customer Interactions APIs

### `POST /api/v1/favorites` / `GET /api/v1/favorites`
Toggle frame favorite status and list customer saved frames.

### `POST /api/v1/compare`
Compare up to 3 spectacle frames side-by-side with match scores and "BEST OVERALL MATCH" highlights.

### `POST /api/v1/try-on`
Save virtual try-on snapshot and canvas optical position adjustments.

---

## 4. Admin APIs

### `POST /api/v1/admin/frames` | `PUT /api/v1/admin/frames/{id}` | `DELETE /api/v1/admin/frames/{id}`
Create, update, or remove spectacle frames in catalog.

### `GET /api/v1/admin/analytics`
Retrieve system scan statistics, quality averages, popular face shapes, and top converted frames.

### `GET /api/v1/admin/recommendation-rules` | `PUT /api/v1/admin/recommendation-rules`
Inspect or update recommendation engine weights (face shape, proportions, skin tone, contrast, eyebrow, size, style).
