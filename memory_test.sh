#!/bin/bash
# Saves your Hindsight key once, then runs the paid memory test (about $0.35 a round).
#   bash memory_test.sh      asks each question once
#   bash memory_test.sh 3    asks each question three times
cd "$(dirname "$0")" || exit 1

# Keep the key and the Python environment out of GitHub.
touch .gitignore
for item in .env .venv/ __pycache__/ last_run.txt last_answers.jsonl; do
  grep -qxF "$item" .gitignore || echo "$item" >> .gitignore
done

if [ ! -s .env ]; then
  read -r -s -p "Paste your Hindsight API key, then press Return (it stays hidden): " key
  echo
  key="$(printf '%s' "$key" | tr -d '[:space:]')"
  [ -n "$key" ] || { echo "No key entered. Run this again."; exit 1; }
  # The paste is hidden, so it is easy to paste twice. Keep one copy.
  rest="${key#hsk_}"
  [ "$rest" != "$key" ] && key="hsk_${rest%%hsk_*}"
  (umask 077; printf 'HINDSIGHT_API_KEY=%s\n' "$key" > .env)
  echo "Key saved on this Mac only, in the hidden file .env"
fi
set -a; . ./.env; set +a

if [ ! -x .venv/bin/python ]; then
  PY=""
  for p in python3.14 python3.13 python3.12 python3.11 python3.10 python3; do
    if command -v "$p" >/dev/null && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
      PY="$p"; break
    fi
  done
  [ -n "$PY" ] || { echo "Python 3.10 or newer is needed: https://www.python.org/downloads/"; exit 1; }
  "$PY" -m venv .venv || exit 1
fi
.venv/bin/python -c 'import hindsight_client' 2>/dev/null || {
  echo "Installing the Hindsight library..."
  .venv/bin/python -m pip install -q hindsight-client || exit 1
}

# Also keep the output in last_run.txt.
cd memory_test || exit 1
set -o pipefail
../.venv/bin/python -u memory_test.py "${1:-1}" 2>&1 | tee last_run.txt
