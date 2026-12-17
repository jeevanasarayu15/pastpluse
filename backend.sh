#!/bin/bash
# Starts the app: the backend and the dashboard together.
#   bash backend.sh         practice mode: free, never contacts Hindsight
#   bash backend.sh live    real Hindsight: $0.10 each time a patient's history is read
#   bash backend.sh test    runs the free tests
cd "$(dirname "$0")" || exit 1
MODE="${1:-practice}"
PORT="${PORT:-8010}"

touch .gitignore
for item in .env .venv/ __pycache__/ .pytest_cache/ '*.db' backups/ node_modules/ _to_delete/ last_run.txt last_answers.jsonl; do
  grep -qxF "$item" .gitignore || echo "$item" >> .gitignore
done

if [ ! -x .venv/bin/python ]; then
  for p in python3.14 python3.13 python3.12 python3.11 python3.10 python3; do
    command -v "$p" >/dev/null &&
      "$p" -c 'import sys; sys.exit(sys.version_info < (3, 10))' &&
      "$p" -m venv .venv && break
  done
  [ -x .venv/bin/python ] || { echo "Python 3.10 or newer is needed: https://www.python.org/downloads/"; exit 1; }
fi
.venv/bin/python -c 'import fastapi, uvicorn, hindsight_client, httpx, pypdf, pytest' 2>/dev/null || {
  echo "Installing what the backend needs..."
  .venv/bin/python -m pip install -q --disable-pip-version-check -r backend/requirements.txt || exit 1
}

case "$MODE" in
  test) cd backend && exec ../.venv/bin/python -m pytest -q ;;
  practice) echo "Practice mode: free. It knows only the sample patients' history." ;;
  live)
    [ -s .env ] || { echo "No API key saved yet. Run: bash memory_test.sh"; exit 1; }
    set -a; . ./.env; set +a
    echo "LIVE mode: each history check costs about \$0.10. Use invented patients only." ;;
  *) echo "Use: bash backend.sh [practice|live|test]"; exit 1 ;;
esac

echo "Open http://127.0.0.1:$PORT   (press Ctrl + C to stop)"
cd backend && MEMORY_MODE="$MODE" exec ../.venv/bin/python -m uvicorn patient_memory.api:create_app \
  --factory --host 127.0.0.1 --port "$PORT"
