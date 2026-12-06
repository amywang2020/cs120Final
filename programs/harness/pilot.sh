#!/bin/bash
set -e
cd "$(dirname "$0")"
source .venv/bin/activate

python check_setup.py
python build_manifest.py pilot
python run.py pilot
python summarize.py pilot
python judge.py pilot
python export_conversations.py pilot
python analyze.py pilot
python figures.py pilot

echo ""
echo "Pilot done. Open data/conversations_pilot.csv and go through the pilot checklist in the README before running: bash main.sh"
