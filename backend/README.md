# AI Spectacle Advisor 🕶️

An **AI-powered spectacle frame recommendation platform** that analyzes facial geometry using Computer Vision to recommend personalized eyewear. Built with FastAPI + Next.js + MediaPipe.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🤖 **AI Face Analysis** | 10-stage computer vision pipeline analyzing 18 facial dimensions |
| 📐 **Face Shape Detection** | Geometric analysis: Oval, Round, Square, Heart, Diamond, Triangle, Oblong |
| 🎨 **Skin Tone & Undertone** | CIELAB colorimetry for Warm / Cool / Neutral palette matching |
| 👁️ **Eye & Eyebrow Analysis** | Spacing, arch, position, and curvature profiling |
| 📏 **Frame Size Estimation** | Bizygomatic width-based S/M/L sizing |
| 🏆 **Ranked Recommendations** | 12 personalized frames ranked by weighted multi-factor score |
| 👓 **Virtual Try-On** | Canvas-based live spectacle overlay using face landmark anchors |
| 🔄 **Side-by-Side Compare** | Compare up to 3 frames across 8 criteria |
| ❤️ **Favorites** | Session-persistent wishlist |
| 🛡️ **Privacy-First** | Photos never stored long-term; instant delete available |
| 🛠️ **Admin Dashboard** | Analytics, recommendation weight tuning, catalog management |
| 📚 **32 Frame Catalog** | Curated luxury & accessible frames across all major shapes |

---

## 🚀 Quick Start

### Prerequisites

- macOS (Apple Silicon or Intel)
- Python 3.9+ (pre-installed on macOS)
- Node.js v20 (auto-installed to `~/.local/node` by setup)

### 1-Command Start

```bash
cd /Users/shanu/Documents/Ai_face_detector
./start.sh
```

Then open **http://localhost:3000** in your browser.

---

## 🏗️ Manual Setup

### Backend (FastAPI + AI Pipeline)

```bash
cd /Users/shanu/Documents/Ai_face_detector

# Activate virtualenv
source backend/venv/bin/activate

# Start backend
python3 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend (Next.js)

```bash
export PATH="$HOME/.local/node/bin:$PATH"
cd /Users/shanu/Documents/Ai_face_detector/frontend
npm run dev
```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/analysis` | Submit face photo for AI analysis |
| GET | `/api/v1/analysis/{id}` | Retrieve analysis results |
| DELETE | `/api/v1/analysis/{id}` | Delete photo (privacy) |
| GET | `/api/v1/frames` | Browse frame catalog (filterable) |
| GET | `/api/v1/frames/{id}` | Get single frame |
| GET | `/api/v1/categories` | Get filter facets |
| POST | `/api/v1/favorites` | Toggle favorite |
| GET | `/api/v1/favorites` | Get session favorites |
| POST | `/api/v1/compare` | Compare multiple frames |
| POST | `/api/v1/try-on` | Save try-on session |
| GET | `/api/v1/admin/analytics` | Admin dashboard data |
| GET | `/api/v1/admin/recommendation-rules` | View AI scoring weights |
| PUT | `/api/v1/admin/recommendation-rules` | Update AI scoring weights |

**Interactive API Docs:** http://localhost:8000/api/v1/docs

---

## 🧠 AI Pipeline Architecture

```
Image Upload / Camera Snapshot
    ↓
Photo Quality Analyzer (lighting, blur, face coverage)
    ↓
Face Detection (MediaPipe Face Detection)
    ↓
Facial Landmark Extraction (MediaPipe Face Mesh — 468 points)
    ↓
Geometric Face Shape Classifier (7 shape categories)
    ↓
Eyebrow & Eye Analyzer (arch, spacing, curvature)
    ↓
Classical Proportion Analyzer (Golden ratio, thirds)
    ↓
Skin Tone & Undertone (CIELAB colorimetry — Warm/Cool/Neutral)
    ↓
Luminance Contrast Analyzer (High/Medium/Low contrast)
    ↓
Anthropometric Frame Size Estimator (S/M/L sizing)
    ↓
Frame Recommendation Engine (weighted multi-factor scoring)
    ↓
Top 12 Ranked Recommendations
```

---

## 📁 Project Structure

```
Ai_face_detector/
├── start.sh              # 🚀 One-command startup
├── backend/
│   ├── main.py           # FastAPI app entry point
│   ├── requirements.txt
│   ├── venv/             # Python virtualenv
│   └── app/
│       ├── api/v1/       # Route handlers
│       ├── core/         # Config, DB, security
│       ├── models/       # SQLAlchemy ORM models
│       ├── schemas/       # Pydantic schemas
│       ├── services/     # Business logic
│       └── repositories/ # DB query layer
├── ai/
│   ├── pipeline/         # Main orchestrator
│   ├── face_detection/   # MediaPipe detector
│   ├── landmarks/        # 468-point mesh
│   ├── face_shape/       # Geometric classifier
│   ├── eyebrow/          # Eyebrow analyzer
│   ├── eye/              # Eye spacing analyzer
│   ├── proportion/       # Classical proportions
│   ├── skin_tone/        # CIELAB colorimetry
│   ├── contrast/         # Luminance contrast
│   ├── frame_measurement/# Frame size estimator
│   ├── recommendation/   # Scoring engine
│   └── try_on/           # Virtual overlay engine
├── database/
│   ├── init_db.py        # Table creation
│   └── seed_data.py      # 32 frame catalog
├── frontend/
│   ├── app/
│   │   ├── page.tsx      # Home / landing
│   │   ├── scan/         # Face capture & upload
│   │   ├── analysis/[id] # AI results page
│   │   ├── frames/       # Full catalog browser
│   │   ├── try-on/[id]   # Virtual try-on canvas
│   │   ├── compare/      # Side-by-side compare
│   │   ├── favorites/    # Wishlist
│   │   └── admin/        # Admin dashboard
│   ├── components/       # Header, Footer
│   ├── lib/              # API client, SVG utils
│   ├── hooks/            # useSession
│   └── types/            # TypeScript types
└── storage/              # Photo storage service
```

---

## 🛡️ Privacy

- Face photos are stored temporarily only during an active session
- Users can delete their photo and analysis profile instantly
- No biometric identification is performed
- No demographic inferences are stored

---

## 🎨 Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14, TypeScript, TailwindCSS |
| Backend | FastAPI, Python 3.9, uvicorn |
| AI / CV | MediaPipe, OpenCV, NumPy, scikit-learn |
| Database | SQLite (aiosqlite) via SQLAlchemy async |
| Styling | Glassmorphism, Playfair Display, Inter |
