#!/usr/bin/env bash
# Start wizard: scaffold a NEW framework instance (persona, identity, themed
# dashboard) by prompting for instance info - or fully non-interactively.
# Usage: ./start.sh <target-dir> [flags]     (./start.sh --help for flags)
set -euo pipefail

command -v python3 >/dev/null 2>&1 || {
  echo "error: python3 is required but not found on PATH" >&2
  exit 1
}

exec python3 "$(dirname "$0")/tools/start_wizard.py" "$@"
