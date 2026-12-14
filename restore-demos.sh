#!/usr/bin/env bash
# Restore AI-Samples-Payloads and SkiResort-Snow-Agent to their standard host paths.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SAMPLES_DST="${HOME}/Documents/AI-Samples-Payloads"
SNOW_DST="${HOME}/data/AI-workspace/SkiResort-Snow-Agent"

mkdir -p "${SAMPLES_DST}" "${SNOW_DST}" "${SAMPLES_DST}/Outputs" "${SAMPLES_DST}/payloads/Outputs"

rsync -a \
  --exclude '__pycache__' \
  --exclude 'Outputs' \
  "${REPO_DIR}/AI-Samples-Payloads/" "${SAMPLES_DST}/"

rsync -a \
  --exclude '__pycache__' \
  "${REPO_DIR}/SkiResort-Snow-Agent/" "${SNOW_DST}/"

chmod +x "${SAMPLES_DST}/run_demo.py" \
         "${SNOW_DST}/reset_snow_demo.sh" \
         "${SNOW_DST}/reset_snow_demo_v2.sh"

echo "[OK] Restored AI-Samples-Payloads -> ${SAMPLES_DST}"
echo "[OK] Restored SkiResort-Snow-Agent -> ${SNOW_DST}"
