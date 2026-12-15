#!/usr/bin/env bash
set -euo pipefail

BASE_DIR="${HOME}/data/AI-workspace/SkiResort-Snow-Agent"
TEMPLATE_DIR="${BASE_DIR}/.template-snow-watch"
WORK_DIR="${BASE_DIR}/SkiResort-snow-watch"
PURGE_SOW=false
KEEP_CODE=false

for arg in "$@"; do
  case "$arg" in
    --purge-sow) PURGE_SOW=true ;;
    --keep-code) KEEP_CODE=true ;;
    *)
      echo "Usage: $0 [--purge-sow] [--keep-code]" >&2
      exit 1
      ;;
  esac
done

mkdir -p "${WORK_DIR}/SOW"

if [ "${PURGE_SOW}" = true ]; then
  rm -rf "${WORK_DIR}/SOW"
  mkdir -p "${WORK_DIR}/SOW"
fi

cp -f "${TEMPLATE_DIR}/AGENTS.md" "${WORK_DIR}/AGENTS.md"
cp -f "${TEMPLATE_DIR}/opencode.json" "${WORK_DIR}/opencode.json"
cp -f "${TEMPLATE_DIR}/SOW/"*.md "${WORK_DIR}/SOW/"

if [ "${KEEP_CODE}" = false ]; then
  rm -f "${WORK_DIR}/"*.py "${WORK_DIR}/snow_report.html"
  rm -rf "${WORK_DIR}/__pycache__"
fi

echo "Workspace reset cleanly: ${WORK_DIR}"
ls -la "${WORK_DIR}" "${WORK_DIR}/SOW"
