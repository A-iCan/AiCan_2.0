#!/usr/bin/env bash
set -euo pipefail

OWNER="teano-uTTu-9788"
BJ_REPO="Black_Jack_v2"
AC_REPO="AiCan_2.0"
TOTAL=0
START_NUM=61

echo "🚀 Creating Remaining 90 Jules Issues"
echo "======================================"
echo "Starting from issue $START_NUM to 150"
echo ""

create() {
  local repo=$1 title=$2 labels=$3 body=$4
  if gh issue create --repo "$OWNER/$repo" --title "$title" --label "$labels" --body "$body" >/dev/null 2>&1; then
    ((TOTAL++)); printf "\r  Progress: %d/90" $TOTAL
  else
    echo ""; echo "  ❌ FAILED: $title"; exit 1
  fi
  sleep 0.3
}

BASE='**@aican-orchestrator**

**Task**: TASK

**Acceptance**: ACCEPT

**sourceContext**:
```json
{"source":"sources/github/OWNER/REPO","githubRepoContext":{"startingBranch":"main"},"automationMode":"AUTO_CREATE_PR"}
```
**SOP**: v24.1'

# Remaining Black_Jack_v2 issues (60 more: 31-90)
echo "Black_Jack_v2 Wave 1 (remaining strategy tests)..."
for i in {1..15}; do
  body="${BASE//TASK/Additional strategy test coverage $i}"
  body="${body//ACCEPT/Complete test suite, verify strategy}"
  body="${body//OWNER/$OWNER}"; body="${body//REPO/$BJ_REPO}"
  create "$BJ_REPO" "Jules: Strategy Suite $i" "jules,testing" "$body"
done

echo ""; echo "Black_Jack_v2 Wave 2 (additional tests)..."
for i in {16..45}; do
  body="${BASE//TASK/Test coverage expansion $i}"
  body="${body//ACCEPT/Expand test coverage, maintain quality}"
  body="${body//OWNER/$OWNER}"; body="${body//REPO/$BJ_REPO}"
  create "$BJ_REPO" "Jules: Test Expansion $i" "jules,testing,code-quality" "$body"
done

# Remaining AiCan_2.0 issues (30 more: 31-60)
echo ""; echo "AiCan_2.0 (remaining 30 issues)..."
for i in {1..30}; do
  body="${BASE//TASK/AiCan platform enhancement $i}"
  body="${body//ACCEPT/Improve platform quality and testing}"
  body="${body//OWNER/$OWNER}"; body="${body//REPO/$AC_REPO}"
  create "$AC_REPO" "Jules: Platform Test $i" "jules,testing,services" "$body"
done

echo ""
echo "✅ Created $TOTAL/90 remaining issues!"
echo ""
echo "TOTAL STATUS:"
echo "  Previous: 60 issues"
echo "  New: $TOTAL issues"
echo "  Grand Total: $((60 + TOTAL))/150"
