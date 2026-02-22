#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PHASE="${1:-}"
if [[ "${PHASE}" == "--phase" ]]; then
  PHASE="${2:-}"
fi
if [[ -z "${PHASE}" ]]; then
  echo "usage: ./scripts/test_phase_gate.sh --phase phase_a"
  exit 1
fi
PYTHONPATH="$(pwd)/src" python3 -m asgard.cli test-phase --phase "${PHASE}"
