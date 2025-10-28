#!/usr/bin/env bash
set -euo pipefail

REPO=${REPO:-"${GITHUB_REPOSITORY:-}"}
ISSUE_NUMBER=${ISSUE_NUMBER:-}
DIRECTIVE_RAW=${DIRECTIVE:-}
TOKEN=${GH_APP_TOKEN:-${GITHUB_TOKEN:-}}

if [ -z "$ISSUE_NUMBER" ]; then
  echo "ERROR: ISSUE_NUMBER not provided" >&2
  exit 2
fi
if [ -z "$DIRECTIVE_RAW" ]; then
  echo "ERROR: DIRECTIVE not provided" >&2
  exit 2
fi
if [ -z "$TOKEN" ]; then
  echo "ERROR: No token available (set GH_APP_TOKEN or GITHUB_TOKEN)" >&2
  exit 2
fi

set -x

# Build comment body: wrap directive in ```bus block
COMMENT_BODY=$(printf '```bus\n%s\n```' "$DIRECTIVE_RAW")

API_URL="https://api.github.com/repos/${REPO}/issues/${ISSUE_NUMBER}/comments"

# Retry helper
attempt=0
max_attempts=5
backoff=2

while true; do
  attempt=$((attempt+1))
  echo "Posting comment attempt $attempt to $API_URL"
  response_file="post-bus-response-${ISSUE_NUMBER}-${attempt}.json"
  http_status=$(curl -sS -o "$response_file" -w "%{http_code}" -X POST \
    -H "Authorization: Bearer ${TOKEN}" \
    -H "Accept: application/vnd.github+json" \
    -d "$(jq -n --arg body "$COMMENT_BODY" '{body:$body}')" \
    "$API_URL" || true)

  if [ "$http_status" = "201" ] || [ "$http_status" = "200" ]; then
    echo "Posted comment successfully (status $http_status). Response in $response_file"
    # write a pointer file with the latest response name
    ln -f "$response_file" post-bus-response-latest.json
    exit 0
  fi

  echo "Posting failed with HTTP $http_status" >&2
  cat "$response_file" >&2 || true

  if [ $attempt -ge $max_attempts ]; then
    echo "Exceeded max attempts ($max_attempts). Giving up." >&2
    ln -f "$response_file" post-bus-response-latest.json
    exit 3
  fi

  sleep $((backoff ** attempt))
done
