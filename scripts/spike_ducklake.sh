#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
./scripts/init_ducklake.sh
./scripts/run_all.sh --run-date "${1:-2026-02-18}"
echo "DuckLake spike completed (serving stays on curated.duckdb)."
