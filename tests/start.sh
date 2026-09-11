#!/bin/bash
# ================================================
# AI Spectacle Advisor — Unified Startup Script
# ================================================
# Starts backend (FastAPI/uvicorn) + frontend (Next.js)

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$PROJECT_DIR/backend"
FRONTEND_DIR="$PROJECT_DIR/frontend"
VENV_DIR="$BACKEND_DIR/venv"
NODE_BIN="$HOME/.local/node/bin"

# Ensure Node.js is on PATH
export PATH="$NODE_BIN:$PATH"

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║         AI Spectacle Advisor v1.0             ║"
echo "╚══════════════════════════════════════════════╝"
echo ""

# Check Python venv
if [ ! -f "$VENV_DIR/bin/activate" ]; then
  echo "⚠️  Python venv not found. Creating..."
  python3 -m venv "$VENV_DIR"
  source "$VENV_DIR/bin/activate"
  pip install --upgrade pip
  pip install -r "$BACKEND_DIR/requirements.txt"
else
  source "$VENV_DIR/bin/activate"
fi

# Check Node.js
if ! command -v node &> /dev/null; then
  echo "❌ Node.js not found. Run: mkdir -p ~/.local/node && curl -sL https://nodejs.org/dist/v20.18.0/node-v20.18.0-darwin-arm64.tar.gz | tar -xz -C ~/.local/node --strip-components=1"
  exit 1
fi

echo "✅ Python: $(python3 --version)"
echo "✅ Node.js: $(node -v)"
echo ""

# Kill any existing servers on ports 3000, 8000
echo "🔄 Cleaning up old processes..."
lsof -ti:8000 | xargs kill -9 2>/dev/null || true
lsof -ti:3000 | xargs kill -9 2>/dev/null || true
sleep 1

# Start Backend (FastAPI)
echo "🚀 Starting Backend API (FastAPI) on http://localhost:8000 ..."
cd "$PROJECT_DIR"
python3 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
echo "   Backend PID: $BACKEND_PID"

# Wait for backend to be ready
echo "   Waiting for backend health check..."
for i in {1..15}; do
  if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
    echo "   ✅ Backend is healthy!"
    break
  fi
  sleep 1
done

# Start Frontend (Next.js)
echo ""
echo "🚀 Starting Frontend (Next.js) on http://localhost:3000 ..."
cd "$FRONTEND_DIR"
npm run dev &
FRONTEND_PID=$!
echo "   Frontend PID: $FRONTEND_PID"

echo ""
echo "══════════════════════════════════════════════"
echo "   🌐 Frontend: http://localhost:3000"
echo "   🔌 Backend:  http://localhost:8000"
echo "   📋 API Docs: http://localhost:8000/api/v1/docs"
echo "══════════════════════════════════════════════"
echo ""
echo "Press Ctrl+C to stop both servers."
echo ""

# Trap Ctrl+C
cleanup() {
  echo ""
  echo "🛑 Shutting down servers..."
  kill $BACKEND_PID 2>/dev/null || true
  kill $FRONTEND_PID 2>/dev/null || true
  # Kill any children
  pkill -P $BACKEND_PID 2>/dev/null || true
  pkill -P $FRONTEND_PID 2>/dev/null || true
  echo "✅ Servers stopped. Goodbye!"
  exit 0
}

trap cleanup SIGINT SIGTERM

# Wait
wait
