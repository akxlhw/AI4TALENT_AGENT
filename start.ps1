# AI4TALENTS-Agent-MVP — Windows One-Click Startup Script
# Phase: 0 — Windows native, no Docker required (uses fakeredis)
# Usage: .\start.ps1

param(
    [switch]$SkipBackend,
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Definition

function Write-Header($text) {
    Write-Host "`n========================================" -ForegroundColor Cyan
    Write-Host "  $text" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
}

# 1. Start Backend
if (-not $SkipBackend) {
    Write-Header "Starting Backend (FastAPI + Uvicorn)"
    $backendPath = Join-Path $ProjectRoot "backend"
    Set-Location $backendPath

    # Create venv if missing
    if (-not (Test-Path "venv")) {
        Write-Host "Creating Python virtual environment..." -ForegroundColor Yellow
        python -m venv venv
    }

    # Activate and install deps
    .\venv\Scripts\Activate.ps1
    pip install -q -r requirements.txt

    # Start uvicorn in background
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$backendPath'; .\venv\Scripts\Activate.ps1; uvicorn app.main:app --reload --port 8001" -WindowStyle Normal
    Write-Host "Backend started on http://localhost:8001" -ForegroundColor Green
    Write-Host "Health: http://localhost:8000/api/v1/agent/recruit/health" -ForegroundColor Gray
}

# 2. Start Frontend
if (-not $SkipFrontend) {
    Write-Header "Starting Frontend (Vite + React)"
    $frontendPath = Join-Path $ProjectRoot "frontend"
    Set-Location $frontendPath

    # Install deps if node_modules missing
    if (-not (Test-Path "node_modules")) {
        Write-Host "Installing npm dependencies..." -ForegroundColor Yellow
        npm install
    }

    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$frontendPath'; npm run dev" -WindowStyle Normal
    Write-Host "Frontend started on http://localhost:5173" -ForegroundColor Green
}

Write-Header "All services launched!"
Write-Host "Open browser: http://localhost:5173" -ForegroundColor Green
Write-Host "Press Ctrl+C in each window to stop services." -ForegroundColor Gray

Set-Location $ProjectRoot
