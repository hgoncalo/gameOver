#!/bin/bash
echo "Running Tuesday Maintenance (Settler)..."
python3 src/fetcher/past_football_data.py
python3 src/fetcher/update_results.py
echo "Done!"