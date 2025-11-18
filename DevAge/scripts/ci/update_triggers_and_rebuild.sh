#!/usr/bin/env bash
set -euo pipefail

# Update Cloud Build triggers to use new configs and retrigger failed builds.
# Usage:
#   export PROJECT_ID="gen-lang-client-0749691400"
#   export TRIGGERS='orchestrator-deploy=cloudbuild.orchestrator.yaml,api-build-smoke=cloudbuild.api.yaml,agent-smoke-harness=cloudbuild.agent-smoke.yaml'
#   ./scripts/ci/update_triggers_and_rebuild.sh
#
# Notes:
# - Requires gcloud, jq, and permissions to read/update Cloud Build triggers in the target project.
# - This script updates trigger filenames where provided, then re-runs triggers and retries recent FAILED builds where trigger+branch data is available.

PROJECT_ID="${PROJECT_ID:-}"
TRIGGERS="${TRIGGERS:-}" # comma-separated list of name=filename
LIMIT="${LIMIT:-100}"

if ! command -v gcloud >/dev/null 2>&1; then
  echo "ERROR: gcloud CLI not found in PATH" >&2
  exit 1
fi
if ! command -v jq >/dev/null 2>&1; then
  echo "ERROR: jq not found in PATH" >&2
  exit 1
fi
if [[ -z "${PROJECT_ID}" ]]; then
  echo "ERROR: Set PROJECT_ID env var first." >&2
  exit 1
fi

echo "Using PROJECT_ID=${PROJECT_ID}"
gcloud config set project "${PROJECT_ID}" >/dev/null

# 1) Optionally update trigger config filenames to ensure new configs are used
if [[ -n "${TRIGGERS}" ]]; then
  IFS=',' read -ra PAIRS <<< "${TRIGGERS}"
  for pair in "${_PAIRS[@]}"; do
    name="${pair%%=*}"
    file="${pair#*=}"
    if [[ -z "${name}" || -z "${file}" ]]; then
      echo "WARN: Skipping malformed trigger mapping: ${pair}"
      continue
    fi
    echo "Updating trigger '${name}' to use file '${file}'..."
    # Use beta update for filename-based triggers
    if ! gcloud beta builds triggers update "${name}" --filename="${file}" --project="${PROJECT_ID}" >/dev/null; then
      echo "WARN: Failed to update trigger '${name}' to '${file}'. Verify trigger exists and uses repo-based config."
    else
      echo "OK: Trigger '${name}' now points to '${file}'."
    }
  done
else
  echo "No TRIGGERS mapping provided; skipping trigger file updates."
fi

# 2) Retrigger last N failed builds where trigger+branch is known
echo "Retriggering last ${LIMIT} FAILED builds with known trigger+branch..."
mapfile -t rows < <(gcloud builds list --project "${PROJECT_ID}" --format=json --limit="${LIMIT}" --filter='status=FAILURE' \
  | jq -r '.[] | {id: .id, triggerId: .triggerId, branch: (.substitutions.BRANCH_NAME // .substitutions.REF_NAME // null)} | @base64')

ret_ok=0
ret_fail=0
manual=0
for row in "${rows[@]:-}"; do
  [[ -z "${row}" ]] && continue
  _jq() { echo "${row}" | base64 --decode | jq -r "$1"; }
  BID=$(_jq '.id')
  TID=$(_jq '.triggerId')
  BR=$(_jq '.branch')
  echo "== Build ${BID} (trigger=${TID:-none}, branch=${BR:-n/a}) =="
  if [[ -n "${TID}" && -n "${BR}" ]]; then
    if gcloud builds triggers run "${TID}" --project "${PROJECT_ID}" --branch="${BR}"; then
      ((ret_ok++)) || true
    else
      echo "WARN: Failed to re-run ${TID}/${BR}"
      ((ret_fail++)) || true
    fi
  else
    echo "MANUAL: No trigger/branch for ${BID}. Consider:"
    echo "  gcloud builds describe ${BID} --project ${PROJECT_ID} --format=yaml"
    echo "  Re-run with: gcloud builds submit --project ${PROJECT_ID} --config=<new_cloudbuild_yaml> [--substitutions=...] <SRC_DIR>"
    ((manual++)) || true
  fi
done

echo "Summary:"
echo "  Retriggered OK: ${ret_ok}"
echo "  Retriggered Failed: ${ret_fail}"
echo "  Manual Needed: ${manual}"

exit 0


