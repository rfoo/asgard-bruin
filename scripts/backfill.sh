#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
FROM="${1:-}"
TO="${2:-}"
if [[ "${FROM}" == "--from" ]]; then
  FROM="${2:-}"
  TO="${4:-}"
fi
if [[ -z "${FROM}" || -z "${TO}" ]]; then
  echo "usage: ./scripts/backfill.sh --from YYYY-MM-DD --to YYYY-MM-DD"
  exit 1
fi
PYTHONPATH="$(pwd)/src" python3 -m asgard.cli backfill --from-date "${FROM}" --to-date "${TO}"
