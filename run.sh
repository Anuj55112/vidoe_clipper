#!/bin/bash

# Prevent OpenMP runtime library conflict segmentation faults on macOS
export KMP_DUPLICATE_LIB_OK=TRUE
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1

# Trap SIGINT (Ctrl+C) and terminate background processes clean
cleanup() {
    echo ""
    echo "========================================================"
    echo "Shutting down ScrollStop AI Studio..."
    kill "$BACKEND_PID" 2>/dev/null
    kill "$FRONTEND_PID" 2>/dev/null
    echo "Done. Goodbye!"
    echo "========================================================"
    exit 0
}
trap cleanup SIGINT

# Resolve directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/frontend"

# Prevent macOS from sleeping while ScrollStop AI servers are running
if command -v caffeinate &> /dev/null; then
    echo "☕ macOS Caffeinate active: Preventing system sleep while servers are running..."
    caffeinate -i -s -w $$ &
fi

echo "========================================================"
echo "             SCROLLSTOP AI LOCAL STUDIO                 "
echo "========================================================"

# Check FFmpeg availability
if ! command -v ffmpeg &> /dev/null; then
    echo "⚠️  WARNING: FFmpeg command was not found on your path."
    echo "ScrollStop AI relies on FFmpeg for all audio-video operations."
    echo "Please install it via Homebrew before using the app:"
    echo "    brew install ffmpeg"
    echo "========================================================"
    echo ""
fi

# Verify Python Venv
if [ ! -d "$BACKEND_DIR/venv" ]; then
    echo "Setting up virtual environment and dependencies..."
    cd "$BACKEND_DIR" || exit
    python3 -m venv venv
    ./venv/bin/pip install --upgrade pip
    ./venv/bin/pip install -r requirements.txt
fi

# Start FastAPI Backend
echo "🚀 Starting FastAPI Backend (http://127.0.0.1:8000)..."
cd "$BACKEND_DIR" || exit
./venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload &
BACKEND_PID=$!

# Wait 2 seconds for backend to initialize database & start worker thread
sleep 2

# Start Next.js Frontend
echo "🚀 Starting Next.js Frontend (http://localhost:3000)..."
cd "$FRONTEND_DIR" || exit
npm run dev &
FRONTEND_PID=$!

echo "========================================================"
echo "Press Ctrl+C to stop both servers."
echo "========================================================"

# Hold process open
wait "$BACKEND_PID" "$FRONTEND_PID"
