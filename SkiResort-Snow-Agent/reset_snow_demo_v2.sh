#!/usr/bin/env bash
set -euo pipefail
BASE_DIR="${HOME}/data/AI-workspace/SkiResort-Snow-Agent"
WORK_DIR="${BASE_DIR}/SkiResort-snow-watch-v2"
TEMPLATE_DIR="${BASE_DIR}/.template-snow-watch-v2"
rm -rf "${WORK_DIR}"
mkdir -p "${WORK_DIR}"
cp -r "${TEMPLATE_DIR}/." "${WORK_DIR}/"
echo "✅ Workspace v2 réinitialisé : ${WORK_DIR}"
