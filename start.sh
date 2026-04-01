#!/bin/bash

# Finora v2.0 Quick Start Script (macOS/Linux)
# Start both backend and frontend servers

echo "================================"
echo "Finora v2.0 - Quick Start"
echo "================================"
echo ""

# Check if .venv exists
if [ ! -d ".venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv .venv
fi

# Activate virtual environment
echo "Activating Python virtual environment..."
source .venv/bin/activate

# Check if dependencies are installed
if ! pip show fastapi > /dev/null 2>&1; then
    echo "Installing Python dependencies..."
    pip install -r requirements.txt
fi

echo ""
echo "================================"
echo "Starting Finora Backend Server"
echo "================================"
echo "Backend will run at: http://localhost:8000"
echo "API Documentation: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C in another terminal to stop backend"
echo ""

# Start backend in background
python -m uvicorn app.main:app --reload &
BACKEND_PID=$!

sleep 3

# Check frontend dependencies
echo ""
echo "Checking frontend dependencies..."
cd frontend

if [ ! -d "node_modules" ]; then
    echo "Installing frontend dependencies..."
    echo "This may take a minute..."
    echo ""
    npm install
fi

echo ""
echo "================================"
echo "Starting Finora Frontend Server"
echo "================================"
echo "Frontend will run at: http://localhost:3000"
echo ""
echo "Servers are starting..."
echo ""

# Start frontend
echo "Starting frontend server..."
npm run dev &
FRONTEND_PID=$!

# Handle cleanup on exit
trap cleanup SIGINT

cleanup() {
    echo ""
    echo "Shutting down servers..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    exit 0
}

# Wait for processes
wait
