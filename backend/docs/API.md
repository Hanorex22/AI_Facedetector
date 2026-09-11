# API Reference — AI Spectacle Advisor

The backend exposes a RESTful API versioned under `/api/v1/`.

Interactive Swagger / OpenAPI UI is accessible at: `http://localhost:8000/api/v1/docs`  
Redoc is available at: `http://localhost:8000/api/v1/redoc`

---

## 1. Analysis Endpoints

### `POST /api/v1/analysis`
Processes a customer face photo and executes the 10-stage AI/CV pipeline.

**Content-Type**: `multipart/form-data`

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `file` | File (Binary) | Optional* | JPG/PNG/WebP image (max 15MB) |
| `image_base64` | String | Optional* | Base64-encoded camera snapshot |
| `session_id` | String | Yes | Customer session identifier |
| `preferences` | JSON String | Optional | e.g. `{"style":"Classic","color":"Dark","budget":"Medium"}` |

*\*Either `file` or `image_base64` must be provided.*

**Response (200 OK):**
```json
{
  "success": true,
  "analysisId": "e1f7b8a0-...",
  "profile": {
    "faceShape": {
      "primaryShape": "OVAL",
      "confidence": 0.91,
      "scores": { "round": 0.08, "oval": 0.91, "square": 0.17, "oblong": 0.23, "heart": 0.09, "diamond": 0.11, "triangle": 0.06 }
    },
    "eyebrow": { "shape": "SOFT_ARCH", "thickness": "MEDIUM", "confidence": 0.86 },
    "eye": { "spacingCategory": "BALANCED", "estimatedIpdMm": 63.5 },
    "skinTone": { "skinTone": "MEDIUM", "undertone": "WARM", "confidence": 0.86 },
    "contrast": { "level": "MEDIUM", "recommendedIntensities": ["Balanced", "Classic"] },
    "frameSize": { "category": "MEDIUM", "estimatedLensWidth": "51-53mm" },
    "recommendedFrameShapes": ["Square", "Round", "Wayfarer", "Rectangle"]
  },
  "topRecommendations": [
    {
      "frameId": "FRAME_001",
      "frameName": "Classic Tortoise Wayfarer",
      "brand": "Ray-Ban",
      "matchScore": 94,
      "breakdown": {
        "faceShape": 96,
        "proportion": 92,
        "size": 94,
        "eyebrow": 88,
        "skinTone": 93,
        "contrast": 95,
        "style": 90
      },
      "explanation": "Your oval face shape pairs exceptionally well with this structured wayfarer design..."
    }
  ]
}
```

---

### `GET /api/v1/analysis/{analysisId}`
Retrieves a previously computed analysis profile and its top frame recommendations.

---

### `DELETE /api/v1/analysis/{analysisId}`
**Privacy Endpoint**: Purges temporary stored images and deletes facial biometric calculation records.

---

## 2. Frame Catalog Endpoints

### `GET /api/v1/frames`
Lists spectacle frames with faceted filtering and pagination.

**Query Parameters:**
- `shape` (string): e.g. "Wayfarer", "Round", "Aviator"
- `color_family` (string): e.g. "Tortoise", "Black", "Gold"
- `size` (string): "Small", "Medium", "Large"
- `brand` (string)
- `style` (string)
- `sort_by`: "popular", "price_asc", "price_desc", "newest"
- `skip` (int, default: 0)
- `limit` (int, default: 50)

---

### `GET /api/v1/categories`
Returns unique faceted attributes across all frames (shapes, colors, sizes, brands, styles).

---

## 3. Interaction Endpoints

### `POST /api/v1/favorites`
Toggles wishlist status for a frame.

### `GET /api/v1/favorites?session_id={sessionId}`
Retrieves all frames favorited in the current session.

### `POST /api/v1/compare`
Compares up to 3 candidate frames with match score evaluation.

### `POST /api/v1/try-on`
Persists virtual try-on snapshots and custom optical adjustments.

---

## 4. Admin Endpoints

- `GET /api/v1/admin/analytics`: Aggregated scan counters and popular shapes.
- `POST /api/v1/admin/frames`: Create a new frame.
- `PUT /api/v1/admin/frames/{id}`: Update an existing frame.
- `DELETE /api/v1/admin/frames/{id}`: Delete a frame.
- `GET /api/v1/admin/recommendation-rules`: Get current algorithmic weights.
- `PUT /api/v1/admin/recommendation-rules`: Update scoring weights in real time.
