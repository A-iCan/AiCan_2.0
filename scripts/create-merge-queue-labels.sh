#!/bin/bash
# Create merge queue labels for PR triage
# Based on GitHub 2025 best practices for priority queue management

set -e

echo "Creating merge queue labels..."

# Priority queue labels
gh label create "queue:hotfix" \
  --color "d73a4a" \
  --description "P0: Hotfix - merge immediately" \
  --force 2>/dev/null || echo "  queue:hotfix already exists"

gh label create "queue:p0" \
  --color "e99695" \
  --description "P0: Critical - high priority" \
  --force 2>/dev/null || echo "  queue:p0 already exists"

gh label create "queue:p1" \
  --color "fbca04" \
  --description "P1: Standard - normal priority" \
  --force 2>/dev/null || echo "  queue:p1 already exists"

gh label create "queue:p2" \
  --color "d4c5f9" \
  --description "P2: Non-critical - low priority" \
  --force 2>/dev/null || echo "  queue:p2 already exists"

# Blocking labels
gh label create "blocked:required-workflow" \
  --color "000000" \
  --description "Blocked: Missing required workflow on branch" \
  --force 2>/dev/null || echo "  blocked:required-workflow already exists"

gh label create "blocked:vercel-access" \
  --color "000000" \
  --description "Blocked: Vercel check failure (@actions not in team)" \
  --force 2>/dev/null || echo "  blocked:vercel-access already exists"

gh label create "blocked:typecheck/tests" \
  --color "000000" \
  --description "Blocked: CI checks failing" \
  --force 2>/dev/null || echo "  blocked:typecheck/tests already exists"

echo "✅ All merge queue labels created successfully"
echo ""
echo "Next steps:"
echo "1. Run bulk workflow sync: gh workflow run ruleset-sync.yml"
echo "2. Monitor Actions tab: https://github.com/A-iCan/AiCan_2.0/actions"
echo "3. Review open PRs and apply queue:* labels as needed"
