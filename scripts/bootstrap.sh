#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if command -v uv >/dev/null 2>&1; then
  uv venv .venv
  . .venv/bin/activate
  uv pip install -e .
else
  python3 -m venv .venv
  . .venv/bin/activate
  python3 -m pip install --upgrade pip
  python3 -m pip install -e .
fi

echo "Bootstrap complete"
