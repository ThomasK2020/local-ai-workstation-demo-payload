#!/usr/bin/env bash
# Sync latest host changes from AI-Samples-Payloads and SkiResort-Snow-Agent back into this Git repository.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SAMPLES_SRC="${HOME}/Documents/AI-Samples-Payloads"
SNOW_SRC="${HOME}/data/AI-workspace/SkiResort-Snow-Agent"

if [ -d "${SAMPLES_SRC}" ]; then
  mkdir -p "${REPO_DIR}/AI-Samples-Payloads"
  rsync -a --delete \
    --exclude '__pycache__' \
    --exclude '*.pyc' \
    --exclude 'Outputs' \
    "${SAMPLES_SRC}/" "${REPO_DIR}/AI-Samples-Payloads/"
  echo "[OK] Synced ${SAMPLES_SRC} -> ${REPO_DIR}/AI-Samples-Payloads"
else
  echo "[WARN] Missing source directory: ${SAMPLES_SRC}" >&2
fi

if [ -d "${SNOW_SRC}" ]; then
  mkdir -p "${REPO_DIR}/SkiResort-Snow-Agent"
  rsync -a --delete \
    --exclude '.git' \
    --exclude '__pycache__' \
    --exclude '*.pyc' \
    "${SNOW_SRC}/" "${REPO_DIR}/SkiResort-Snow-Agent/"
  echo "[OK] Synced ${SNOW_SRC} -> ${REPO_DIR}/SkiResort-Snow-Agent"
else
  echo "[WARN] Missing source directory: ${SNOW_SRC}" >&2
fi
