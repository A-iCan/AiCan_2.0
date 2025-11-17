#!/usr/bin/env bash
set -euo pipefail
#
# Guardrail: Validate cloudbuild.yaml does not contain unescaped Cloud Build substitution-like
# bash variables that should be runtime variables (e.g., $ORCH_URL must be $$ORCH_URL).
# This prevents generic::invalid_argument for build.substitutions.
#
# Fails (exit 1) if:
#  - Single-dollar usage of ORCH_URL in cloudbuild.yaml (e.g., $ORCH_URL)
#  - Single-dollar assignment invoking subshell (e.g., ORCH_URL=$(gcloud ...))
#

CB_FILE="cloudbuild.yaml"
if [[ ! -f "$CB_FILE" ]]; then
  echo "cloudbuild.yaml not found; skipping guardrail (pass by default)."
  exit 0
fi

bad=0

# Detect single-dollar ORCH_URL usages not already escaped with $$
if grep -nE '\$ORCH_URL' "$CB_FILE" | grep -v '\$\$ORCH_URL' >/dev/null 2>&1; then
  echo "Found unescaped \$ORCH_URL in $CB_FILE (must be \$\$ORCH_URL):"
  grep -nE '\$ORCH_URL' "$CB_FILE" | grep -v '\$\$ORCH_URL' || true
  bad=1
fi

# Detect single-dollar subshell assignment ORCH_URL=$(...) (must be ORCH_URL=$$(...))
if grep -nE 'ORCH_URL=\$\(' "$CB_FILE" | grep -v 'ORCH_URL=\$\$\(' >/dev/null 2>&1; then
  echo "Found unescaped ORCH_URL=\$(...) in $CB_FILE (must be ORCH_URL=\$\$(...)):"
  grep -nE 'ORCH_URL=\$\(' "$CB_FILE" | grep -v 'ORCH_URL=\$\$\(' || true
  bad=1
fi

if [[ "$bad" -ne 0 ]]; then
  echo "cloudbuild.yaml guardrail: FAILED"
  exit 1
fi

echo "cloudbuild.yaml guardrail: PASSED"
exit 0


