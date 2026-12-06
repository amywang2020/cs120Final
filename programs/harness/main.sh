#!/bin/bash
set -e
cd "$(dirname "$0")"
source .venv/bin/activate

if command -v caffeinate > /dev/null; then
    caffeinate -i -w $$ &
fi

python build_manifest.py main
python run.py main
python summarize.py main
python judge.py main
python make_label_sheets.py main
python export_conversations.py main
python analyze.py main
python figures.py main

echo ""
echo "Main run done. Results: data/analysis_main/. Label sheets: data/labels_main_*.csv"
