#!/bin/bash
set -e

DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$DIR/backend/.venv"

echo "=== Claude Work Tracker ==="
echo ""

# ── Check Python ──
if ! command -v python3 &> /dev/null; then
    echo "Error: python3 not found. Please install Python 3.10+"
    exit 1
fi

# ── Check Node ──
if ! command -v node &> /dev/null; then
    echo "Error: node not found. Please install Node.js 18+"
    exit 1
fi

# ── Kill any existing processes on our ports ──
lsof -ti :8000 | xargs kill -9 2>/dev/null || true
lsof -ti :5173 | xargs kill -9 2>/dev/null || true

# ── Backend: venv + deps ──
if [ ! -d "$VENV_DIR" ]; then
    echo "[1/3] Creating Python venv..."
    python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"

if ! python3 -c "import fastapi" 2>/dev/null; then
    echo "[2/3] Installing backend dependencies..."
    pip install -r "$DIR/backend/requirements.txt" -q
fi

# ── Frontend: npm deps ──
if [ ! -d "$DIR/frontend/node_modules" ]; then
    echo "[3/3] Installing frontend dependencies..."
    cd "$DIR/frontend" && npm install -q
fi

# ── Start services ──
echo ""
echo "Starting backend on :8000 ..."
cd "$DIR/backend" && python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

echo "Starting frontend on :5173 ..."
cd "$DIR/frontend" && npx vite --host --port 5173 --strictPort &
FRONTEND_PID=$!

# Clean up on exit
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM EXIT

sleep 2
echo ""
echo "============================================"
echo "  Dashboard:  http://localhost:5173"
echo "  API Docs:   http://localhost:8000/docs"
echo "============================================"
echo ""
echo "Press Ctrl+C to stop."

wait
