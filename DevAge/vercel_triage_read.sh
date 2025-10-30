#!/usr/bin/env bash
set -euo pipefail

TEAM="uttu-9788-projects"
PROJECT_NAME="AiCan_Read"

need(){ command -v "$1" >/dev/null || { echo "Missing $1"; exit 1; }; }
need vercel; need jq; need awk; need sed || true

vercel whoami >/dev/null 2>&1 || vercel login
vercel switch "$TEAM" >/dev/null || true

echo "[Project] Resolve project id…"
PROJECTS_JSON="$(vercel api /v9/projects)"
PROJECT_ID="$(echo "$PROJECTS_JSON" | jq -r '.projects[] | select(.name=="'"$PROJECT_NAME"'") .id' | head -n1)"
[ -n "$PROJECT_ID" ] || { echo "Project not found: $PROJECT_NAME"; exit 2; }
printf "PROJECT_ID=%s\n" "$PROJECT_ID"

echo "[Deployments] Last 10:"
DEP_JSON="$(vercel api "/v6/deployments?projectId=${PROJECT_ID}&limit=10")"
echo "$DEP_JSON" | jq -r '
  .deployments[] |
  @tsv "\(.state)\t\(.meta.githubCommitRef // .target // "-")\t\(.meta.githubCommitSha // .meta.commitSha // "-")\t\(.url)\t\(.uid)"' \
| awk 'BEGIN{printf "%-8s  %-12s  %-9s  %-40s  %-s\n","STATE","BRANCH","COMMIT","URL","ID"}
       {printf "%-8s  %-12s  %-9s  %-40s  %-s\n",$1,$2,substr($3,1,7),$4,$5}'

FAIL_ID="$(echo "$DEP_JSON" | jq -r '.deployments[] | select(.state=="ERROR") | .uid' | head -n1)"
if [ -z "$FAIL_ID" ] || [ "$FAIL_ID" = "null" ]; then
  echo "[Info] No failing deployment in last 10."
  exit 0
fi

echo "[Inspect] Failing deployment: $FAIL_ID"
vercel api "/v13/deployments/${FAIL_ID}" | jq '{id,name,url,state,error,build,builds,routesError,createdAt,ready,target}'

echo "[Open] https://vercel.com/${TEAM}/${PROJECT_NAME}/deployments/${FAIL_ID}"
