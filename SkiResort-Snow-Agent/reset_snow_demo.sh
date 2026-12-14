#!/usr/bin/env bash
set -euo pipefail
BASE_DIR="${HOME}/data/AI-workspace/SkiResort-Snow-Agent"
WORK_DIR="${BASE_DIR}/zurich-snow-watch"
TEMPLATE_DIR="${BASE_DIR}/.template-snow-watch"
rm -rf "${WORK_DIR}"
mkdir -p "${WORK_DIR}"
cp -r "${TEMPLATE_DIR}/." "${WORK_DIR}/"
echo "✅ Workspace réinitialisé : ${WORK_DIR}"
