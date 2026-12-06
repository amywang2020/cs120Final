#!/bin/bash
set -e
cd "$(dirname "$0")"

PYTHON=""
for candidate in python3.13 python3.12 python3.11 python3; do
    if command -v "$candidate" > /dev/null && "$candidate" -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"; then
        PYTHON="$candidate"
        break
    fi
done

if [ -z "$PYTHON" ]; then
    echo "This needs Python 3.11 or newer. Install it from https://www.python.org/downloads/ then run: bash setup.sh"
    exit 1
fi

echo "Using $($PYTHON --version)"
"$PYTHON" -m venv .venv
source .venv/bin/activate
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt
echo ""
echo "Setup done. Next: paste your four API keys into keys.env, then run: bash pilot.sh"
