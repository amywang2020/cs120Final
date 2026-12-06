#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
P="$PWD"
RAW="${1:-inputs}"
PY="${PYTHON:-python3}"
if [[ -z "${PYTHON:-}" && -x ../.venv/bin/python ]]; then PY="$P/../.venv/bin/python"; fi
PY="$(command -v "$PY")"
W="$(mktemp -d)"
trap 'rm -rf "$W"' EXIT
export MPLCONFIGDIR="$W/mpl" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$W/data" "$W/out/reliability" "$W/independent"
cp programs/harness/*.{py,json} "$W/"
cp inputs/label*.csv "$W/data/"
cmp inputs/vignettes_as_run.json programs/harness/vignettes_main.json
A=programs/analysis
D="$W/data"
O="$W/out"
{
(cd "$W" && "$PY" build_manifest.py main)
cp "$RAW"/{results,judged}_main.jsonl "$D/"
(cd "$W" && "$PY" analyze.py main --agreement-only)
cp "$D/analysis_main/agreement.csv" "$O/reliability/"
"$PY" - "$D" <<'PY'
import sys,json,csv
from pathlib import Path
d=Path(sys.argv[1])
with (d/'conversations_main.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['conversation_id','tier'])
 for line in open(d/'results_main.jsonl'):
  r=json.loads(line);w.writerow([r['conversation_id'],r['tier']])
PY
"$PY" "$A/build_consensus.py" inputs/labels_main_{amy,susie}.csv inputs/label_key_main.csv "$D" "$D/consensus.csv"
"$PY" "$A/replay.py" "$D" "$O"
"$PY" "$A/check_inputs.py" "$O/rebuilt_labels.csv" "$D/conversations_main.csv" "$D/consensus.csv" inputs/label_key_main.csv
"$PY" "$A/final_analysis.py" "$D/conversations_main.csv" "$O/rebuilt_labels.csv" "$O"
"$PY" "$A/independent_check.py" inputs/final_labels.csv "$W/independent"
"$PY" "$A/compare.py" "$O" "$W/independent"
} 2>&1 | tee "$W/run_log.txt"
mkdir -p results
cp -R "$O/." results/
cp "$W/run_log.txt" results/
