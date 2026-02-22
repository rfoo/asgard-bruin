#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
uv run --extra dev pre-commit install --install-hooks
echo "pre-commit hooks installed"
