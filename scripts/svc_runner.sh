#!/usr/bin/env bash
# scripts/svc_runner.sh
# SVC (System Validation Check) harness to create N small docs PRs for testing

set -e

N=${1:-10}
BRANCH_BASE="autonomy-svc"
REPO="${GITHUB_REPOSITORY:-teano-uTTu-9788/AiCan_2.0}"

echo "SVC Runner: Creating $N test PRs for $REPO"

for i in $(seq 1 $N); do
  timestamp=$(date +%s)
  b="${BRANCH_BASE}-${i}-${timestamp}"
  
  echo "Creating test PR $i/$N (branch: $b)"
  
  # Create branch
  git checkout -b "$b"
  
  # Create test file
  file="docs/autonomy_svc_${i}_${timestamp}.md"
  echo "# SVC Test $i" > "$file"
  echo "" >> "$file"
  echo "This is an automated SVC test file created at $(date)" >> "$file"
  echo "" >> "$file"
  echo "Test ID: $i" >> "$file"
  echo "Timestamp: $timestamp" >> "$file"
  
  # Add and commit
  git add "$file"
  git commit -m "svc: test auto-merge $i"
  
  # Push branch
  git push origin "$b"
  
  # Create PR with AGENT_META
  agent_meta='{"confidence":0.99,"lines_changed":6,"agent_id":"svc_runner","model_version":"test"}'
  pr_body="SVC test $i

This is an automated test PR to validate the bounded autonomy sandbox.

<!--AGENT_META-->${agent_meta}<!--/AGENT_META-->"
  
  if command -v gh &> /dev/null; then
    gh pr create \
      --title "SVC Test $i: Autonomy Sandbox Validation" \
      --body "$pr_body" \
      --base main \
      --head "$b"
    echo "  ✓ PR created"
  else
    echo "  ⚠ GitHub CLI (gh) not available, PR not created"
    echo "  Branch pushed: $b"
  fi
  
  # Return to main
  git checkout main
  
  # Small delay to avoid rate limiting
  sleep 2
done

echo ""
echo "SVC Runner complete: Created $N test PRs"
echo "Monitor auto-merge worker logs to see results"
