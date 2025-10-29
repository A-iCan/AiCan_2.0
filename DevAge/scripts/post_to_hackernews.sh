#!/usr/bin/env bash
# Automated Hacker News submission via API
# Requires: HN_USERNAME, HN_PASSWORD env vars

set -euo pipefail

HN_USERNAME="${HN_USERNAME:-}"
HN_PASSWORD="${HN_PASSWORD:-}"
TITLE="Show HN: MergeProof – Design System Hardening Audits (\$1.5k–\$2.5k, 3 days)"
URL="https://teano-uttu-9788.github.io/AiCan_2.0/mergeproof.html"
TEXT="We built MergeProof to solve a problem we saw repeatedly: design systems that look great in Storybook but have privacy leaks, accessibility gaps, and performance issues in production.

MergeProof delivers:
- Deep source analysis (not just screenshots)
- Ready-to-merge PRs with fixes
- 3-day turnaround
- \$1.5k-\$2.5k fixed price

We use a hybrid approach: automated tooling + senior developer review. Happy to answer questions!"

if [[ -z "$HN_USERNAME" ]] || [[ -z "$HN_PASSWORD" ]]; then
  echo "❌ HN_USERNAME and HN_PASSWORD required"
  echo "📋 Manual submission required:"
  echo "   URL: https://news.ycombinator.com/submit"
  echo "   Title: $TITLE"
  echo "   URL: $URL"
  exit 1
fi

echo "🚀 Posting to Hacker News..."
echo "   Title: $TITLE"
echo "   URL: $URL"

# HN uses form-based submission - requires cookies/session
# For now, provide manual instructions with pre-filled URL
ENCODED_TITLE=$(printf %s "$TITLE" | jq -sRr @uri)
ENCODED_URL=$(printf %s "$URL" | jq -sRr @uri)

echo ""
echo "✅ Pre-filled submission URL:"
echo "https://news.ycombinator.com/submitlink?u=${ENCODED_URL}&t=${ENCODED_TITLE}"
echo ""
echo "📋 Open the URL above in your browser (must be logged in to HN)"

