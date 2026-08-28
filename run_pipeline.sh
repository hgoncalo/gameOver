#!/bin/bash

echo "Starting GameOver Pipeline..."
echo "==============================="

echo "[1/5] Downloading Historical Data (Football-Data)..."
python3 src/fetcher/past_football_data.py

echo "[2/5] Updating Bet Results..."
python3 src/fetcher/update_results.py

echo "[3/5] Processing Advanced Metrics (dbt)..."
python -c "from dbt.cli.main import dbtRunner; dbtRunner().invoke(['run', '--project-dir', 'dbt_gameover', '--profiles-dir', 'dbt_gameover'])"

echo "[4/5] Generating Value Predictions (AI)..."
python3 src/predictor/predict_matchweek.py

echo "[5/5] Downloading Real Odds from API & Filtering..."
python3 src/fetcher/odds.py

echo "==============================="
echo "Pipeline completed successfully!"