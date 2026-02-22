#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHONPATH="$(pwd)/src" python3 -m asgard.cli ducklake-maintenance
