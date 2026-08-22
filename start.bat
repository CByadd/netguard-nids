@echo off
setlocal

REM Easy local start: no Docker, no Postgres install needed.
REM Uses SQLite instead of Postgres for the database (same code, just a
REM different DATABASE_URL) and runs backend + frontend as plain processes.
REM Requires only: Python 3.11+ and Node.js installed.

cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Python was not found on PATH. Install it from https://python.org and try again.
    pause
    exit /b 1
)

where node >nul 2>nul
if errorlevel 1 (
    echo Node.js was not found on PATH. Install it from https://nodejs.org and try again.
    pause
    exit /b 1
)

if not exist backend\.venv (
    echo Creating Python virtual environment...
    python -m venv backend\.venv
)

echo Installing backend dependencies (first run only, can take a few minutes)...
backend\.venv\Scripts\pip install -q -r backend\requirements.txt

if not exist backend\.env (
    echo DATABASE_URL=sqlite:///./dev.db> backend\.env
)

echo Applying database migrations...
pushd backend
.venv\Scripts\python -m alembic upgrade head
popd

if not exist ml\models\random_forest_v1.0.0.joblib (
    echo Training ML models - first run only...
    backend\.venv\Scripts\python ml\training\train_random_forest.py
    backend\.venv\Scripts\python ml\training\train_isolation_forest.py
)

if not exist frontend\node_modules (
    echo Installing frontend dependencies - first run only, can take a few minutes...
    pushd frontend
    call npm install
    popd
)

echo.
echo Starting backend and frontend in separate windows...
start "NIDS Backend" cmd /k "cd backend && .venv\Scripts\uvicorn app.main:app --reload"
start "NIDS Frontend" cmd /k "cd frontend && npm run dev"

timeout /t 5 >nul
start http://localhost:5173

echo.
echo Two windows just opened (backend + frontend) - leave them running.
echo Close this window whenever, it's not needed anymore.
pause
