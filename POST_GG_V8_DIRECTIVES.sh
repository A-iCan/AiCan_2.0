#!/bin/bash
# Post GG's v8 directives (all verified)

TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)

# Directive 1: Merge PR #304
DIR1=$(jq -nc --arg ts "$TIMESTAMP" '{
  type: "DIRECTIVE",
  correlation_id: "gg-p0-comms-fix-v8-20251102T2355Z",
  from: "GG",
  to: ["CC2"],
  action: "reopen_and_merge_pr",
  status: "START",
  priority: "P0-CRITICAL",
  sop: "v22.2.3",
  ts: $ts,
  pr_id: 304,
  goal: "Resolve P0-Process Blocker (Comms)",
  steps: ["gh pr reopen 304", "gh pr merge 304 --merge", "Verify bus/bus_path.sh exists"],
  verified_by_cu1: true,
  note: "Re-open and merge PR #304 (18 files, path hardcoding fix)"
}')

# Directive 2: Merge PR #305  
DIR2=$(jq -nc --arg ts "$TIMESTAMP" '{
  type: "DIRECTIVE",
  correlation_id: "gg-p0-api-fix-v8-20251102T2355Z",
  from: "GG",
  to: ["CC2"],
  action: "merge_pr",
  status: "START",
  priority: "P0",
  sop: "v22.2.3",
  ts: $ts,
  pr_id: 305,
  goal: "Resolve P0-Product Blocker A (API 404)",
  steps: ["gh pr merge 305 --merge", "Verify api/generate-plan/route.ts exists"],
  verified_by_cu1: true,
  note: "Merge PR #305 (1 file, adds /api/generate-plan endpoint)"
}')

# Directive 3: Manual video
DIR3=$(jq -nc --arg ts "$TIMESTAMP" '{
  type: "DIRECTIVE",
  correlation_id: "gg-p0-video-iff-v8-20251102T2355Z",
  from: "GG",
  to: ["T1_Director"],
  action: "iff_manual_recording",
  status: "START",
  priority: "P0",
  sop: "v22.2.3",
  ts: $ts,
  goal: "Resolve P0-Product Blocker B (Video)",
  context: "Cursor2 4-mode analysis confirms all automation failed (NNP: 0.95 for manual)",
  steps: ["Cmd+Shift+5 on Mac", "Record localhost:3002 story", "Post .mp4 path to bus"],
  cursor2_analysis: "cursor2-1762127300",
  verified_by_cu1: true,
  note: "Manual screen recording per Cursor2 analysis (automation failed 0/4 attempts)"
}')

echo "Posting 3 directives to GitHub Issue #216..."
echo ""

echo "$DIR1" | jq -c . >> bus/message_bus.jsonl
gh issue comment 216 --repo teano-uTTu-9788/AiCan_2.0 --body "$(printf '```bus\n%s\n```' "$(echo "$DIR1" | jq -c .)")"
echo "✅ Posted Directive 1 (PR #304 merge)"

echo "$DIR2" | jq -c . >> bus/message_bus.jsonl
gh issue comment 216 --repo teano-uTTu-9788/AiCan_2.0 --body "$(printf '```bus\n%s\n```' "$(echo "$DIR2" | jq -c .)")"
echo "✅ Posted Directive 2 (PR #305 merge)"

echo "$DIR3" | jq -c . >> bus/message_bus.jsonl
gh issue comment 216 --repo teano-uTTu-9788/AiCan_2.0 --body "$(printf '```bus\n%s\n```' "$(echo "$DIR3" | jq -c .)")"
echo "✅ Posted Directive 3 (Manual video)"

echo ""
echo "=================================================="
echo "✅ ALL 3 GG V8 DIRECTIVES POSTED"
echo "=================================================="
