#!/usr/bin/env bash
# One-shot setup for this framework instance (macOS / Linux).
# Windows: use setup.ps1 instead.
#
# Creates an isolated .venv (bare `pip install` fails on modern macOS/Linux
# with a PEP 668 "externally-managed-environment" error), installs anything
# listed in requirements.txt, then verifies the install by running the evals.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

command -v python3 >/dev/null 2>&1 || { echo "error: python3 not found on PATH" >&2; exit 1; }

if [ ! -d .venv ]; then
  python3 -m venv .venv
  echo "[setup] created .venv"
fi
VENV_PY=".venv/bin/python"

if [ -f requirements.txt ] && grep -qE '^[[:space:]]*[^#[:space:]]' requirements.txt; then
  "$VENV_PY" -m pip install --quiet --upgrade pip
  "$VENV_PY" -m pip install --quiet -r requirements.txt
  echo "[setup] installed requirements.txt into .venv"
else
  echo "[setup] no Python dependencies to install (core framework is stdlib-only)"
fi

echo "[setup] verifying: evals/run_evals.py"
"$VENV_PY" evals/run_evals.py

cat <<'EOF'

[setup] complete. Next:
  1. Open your agent runtime here (cursor, claude, cortex, ...).
  2. Paste KICKOFF_PROMPT.md as the first message.
When a task needs the installed deps, run python via .venv/bin/python.
EOF
