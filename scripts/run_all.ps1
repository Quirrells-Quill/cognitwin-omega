$ErrorActionPreference = "Stop"

# Ensure we run from the project root
Set-Location $PSScriptRoot\..
$env:PYTHONPATH = (Get-Location).Path

Write-Host "=== CogniTwin-Omega Full Stack Runner ===" -ForegroundColor Cyan

# 1. Start Postgres / Check connection
Write-Host "[1/6] Checking Postgres connection..." -ForegroundColor Yellow
if (Get-Command psql -ErrorAction SilentlyContinue) {
    try {
        $null = psql -U postgres -c "SELECT 1;" 2>&1
        Write-Host "Postgres is running." -ForegroundColor Green
    } catch {
        Write-Host "Warning: Postgres connection failed. Falling back to SQLite if not configured." -ForegroundColor DarkYellow
    }
} else {
    Write-Host "Warning: psql not found. Assuming SQLite fallback." -ForegroundColor DarkYellow
}

# 2. Run db/schema.sql
Write-Host "[2/6] Initializing database schema..." -ForegroundColor Yellow
python -c "from db.connect import init_db_schema; init_db_schema()"

# 3. Run data_gen/replay.py
Write-Host "[3/6] Running historical replay to pre-populate baselines (30 days)..." -ForegroundColor Yellow
python data_gen/replay.py

# 4. Train Models
Write-Host "[4/6] Training Graph Engine..." -ForegroundColor Yellow
python scripts/train_graph_engine.py

Write-Host "Training Behavioral Engine..." -ForegroundColor Yellow
python scripts/train_behavioral_engine.py

Write-Host "Training Fusion Classifier..." -ForegroundColor Yellow
python fusion/train_classifier.py

# 5 & 6. Start Services
Write-Host "[5/6] Starting FastAPI on port 8000..." -ForegroundColor Yellow
$uvicornProcess = Start-Process -NoNewWindow -PassThru uvicorn "api.main:app --host 127.0.0.1 --port 8000"

Write-Host "[INIT] Waiting 15 seconds for FastAPI to fully initialize models..." -ForegroundColor Yellow
Start-Sleep -Seconds 15

Write-Host "[6/6] Starting synthetic ambient traffic generator..." -ForegroundColor Yellow
$generatorProcess = Start-Process -NoNewWindow -FilePath "python" -ArgumentList "data_gen/generator.py --rate 0.05"

Write-Host "=== System is fully initialized and running! ===" -ForegroundColor Green
Write-Host "Dashboard API available at http://localhost:8000" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop all services." -ForegroundColor Cyan

try {
    # Keep script alive to allow Ctrl+C trapping
    while ($true) {
        Start-Sleep -Seconds 1
    }
} finally {
    Write-Host "Stopping services..." -ForegroundColor Yellow
    Stop-Process -Id $uvicornProcess.Id, $generatorProcess.Id -Force -ErrorAction SilentlyContinue
}
