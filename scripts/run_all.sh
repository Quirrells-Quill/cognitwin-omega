#!/usr/bin/env bash
set -e

# Ensure we run from the project root
cd "$(dirname "$0")/.."
export PYTHONPATH="$(pwd)"

echo "=== CogniTwin-Omega Full Stack Runner ==="

# 1. Start Postgres / Check connection
echo "[1/6] Checking Postgres connection..."
if command -v psql &> /dev/null; then
    if psql -U postgres -c "SELECT 1;" &> /dev/null; then
        echo "Postgres is running."
    else
        echo "Warning: Postgres is installed but connection failed. Falling back to SQLite if not configured."
    fi
else
    echo "Warning: psql not found. Assuming SQLite fallback."
fi

# 2. Run db/schema.sql
echo "[2/6] Initializing database schema..."
python -c "from db.connect import init_db_schema; init_db_schema()"

# 3. Run data_gen/replay.py
echo "[3/6] Running historical replay to pre-populate baselines (30 days)..."
python data_gen/replay.py

# 4. Train Models
echo "[4/6] Training Graph Engine..."
python scripts/train_graph_engine.py

echo "Training Behavioral Engine..."
python scripts/train_behavioral_engine.py

echo "Training Fusion Classifier..."
python fusion/train_classifier.py

# 5 & 6. Start Services
echo "[5/6] Starting FastAPI on port 8000 (background)..."
uvicorn api.main:app --host 127.0.0.1 --port 8000 &
UVICORN_PID=$!

echo "[6/6] Starting synthetic ambient traffic generator (background)..."
python data_gen/generator.py --rate 0.1 &
GENERATOR_PID=$!

echo "=== System is fully initialized and running! ==="
echo "Dashboard API available at http://localhost:8000"
echo "Press Ctrl+C to stop all services."

# Trap SIGINT to stop background processes gracefully
trap "kill $UVICORN_PID $GENERATOR_PID; exit" INT TERM

# Wait for background processes
wait $UVICORN_PID $GENERATOR_PID
