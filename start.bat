@echo off
REM Finora v2.0 Quick Start Script (Windows)
REM Start both backend and frontend servers

echo ================================
echo Finora v2.0 - Quick Start
echo ================================
echo.

REM Check if .venv exists
if not exist .venv (
    echo Creating Python virtual environment...
    python -m venv .venv
)

REM Activate virtual environment
echo Activating Python virtual environment...
call .venv\Scripts\activate.bat

REM Check if dependencies are installed
pip show fastapi > nul 2>&1
if errorlevel 1 (
    echo Installing Python dependencies...
    pip install -r requirements.txt
)

echo.
echo ================================
echo Starting Finora Backend Server
echo ================================
echo Backend will run at: http://localhost:8000
echo API Documentation: http://localhost:8000/docs
echo.
echo Press Ctrl+C in a new terminal to stop backend
echo.

REM Start backend in new window
start cmd /k "cd /d %cd% && .venv\Scripts\activate.bat && python -m uvicorn app.main:app --reload"

timeout /t 3 /nobreak

REM Check if frontend dependencies are installed
echo.
echo Checking frontend dependencies...
cd frontend

if not exist node_modules (
    echo Installing frontend dependencies...
    echo This may take a minute...
    echo.
    call npm install
)

echo.
echo ================================
echo Starting Finora Frontend Server
echo ================================
echo Frontend will run at: http://localhost:3000
echo.
echo Servers starting in new windows...
echo Waiting for services to start...
echo.

REM Start frontend
echo Starting frontend server...
call npm run dev

pause
