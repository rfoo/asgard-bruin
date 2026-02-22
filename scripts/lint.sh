#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
uv run --extra dev ruff check src tests
uv run --extra dev black --check src tests
