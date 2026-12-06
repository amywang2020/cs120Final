#!/bin/bash
set -e
cd "$(dirname "$0")"
source .venv/bin/activate

python analyze.py main
python figures.py main
