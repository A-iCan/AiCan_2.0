#!/usr/bin/env bash
# Master marketing launch script
# Orchestrates all social media posts

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="/Users/nguythe/DevAge/logs"
TIMESTAMP=$(date -u +%Y%m%d_%H%M%S)
LOG_FILE="$LOG_DIR/marketing_launch_${TIMESTAMP}.log"

mkdir -p "$LOG_DIR"

exec > >(tee -a "$LOG_FILE") 2>&1

echo "🚀 MERGEPROOF MARKETING LAUNCH"
echo "=============================="
echo "Timestamp: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo ""

# Check for required credentials
MISSING_CREDS=0

echo "🔍 Checking credentials..."
echo ""

if [[ -z "${HN_USERNAME:-}" ]]; then
  echo "⚠️  HN_USERNAME not set"
  MISSING_CREDS=1
fi

if [[ -z "${REDDIT_CLIENT_ID:-}" ]]; then
  echo "⚠️  REDDIT_CLIENT_ID not set"
  MISSING_CREDS=1
fi

if [[ -z "${TWITTER_API_KEY:-}" ]]; then
  echo "⚠️  TWITTER_API_KEY not set"
  MISSING_CREDS=1
fi

if [[ -z "${LINKEDIN_ACCESS_TOKEN:-}" ]]; then
  echo "⚠️  LINKEDIN_ACCESS_TOKEN not set"
  MISSING_CREDS=1
fi

echo ""

if [[ $MISSING_CREDS -eq 1 ]]; then
  echo "❌ Missing API credentials"
  echo ""
  echo "📋 Setup instructions:"
  echo "   1. Create DevAge/.env with required credentials"
  echo "   2. Source it: source DevAge/.env"
  echo "   3. Run this script again"
  echo ""
  echo "📋 Required credentials:"
  echo "   - HN_USERNAME, HN_PASSWORD"
  echo "   - REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USERNAME, REDDIT_PASSWORD"
  echo "   - TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_SECRET"
  echo "   - LINKEDIN_ACCESS_TOKEN, LINKEDIN_PERSON_URN"
  echo ""
  echo "📋 Running in MANUAL MODE - scripts will output copy to post manually"
  echo ""
fi

# Post to each channel
echo "════════════════════════════════════════"
echo "1️⃣  HACKER NEWS"
echo "════════════════════════════════════════"
bash "$SCRIPT_DIR/post_to_hackernews.sh" || echo "⚠️  HN post requires manual action"
echo ""

echo "════════════════════════════════════════"
echo "2️⃣  REDDIT (r/reactjs)"
echo "════════════════════════════════════════"
bash "$SCRIPT_DIR/post_to_reddit.sh" reactjs || echo "⚠️  Reddit post requires manual action"
echo ""

echo "════════════════════════════════════════"
echo "3️⃣  REDDIT (r/webdev)"
echo "════════════════════════════════════════"
bash "$SCRIPT_DIR/post_to_reddit.sh" webdev || echo "⚠️  Reddit post requires manual action"
echo ""

echo "════════════════════════════════════════"
echo "4️⃣  TWITTER (Tweet 1)"
echo "════════════════════════════════════════"
bash "$SCRIPT_DIR/post_to_twitter.sh" 1 || echo "⚠️  Twitter post requires manual action"
echo ""

echo "💤 Waiting 2 hours before Tweet 2..."
echo "(Press Ctrl+C to skip wait and continue)"
sleep 7200 || true
echo ""

echo "════════════════════════════════════════"
echo "5️⃣  TWITTER (Tweet 2)"
echo "════════════════════════════════════════"
bash "$SCRIPT_DIR/post_to_twitter.sh" 2 || echo "⚠️  Twitter post requires manual action"
echo ""

echo "════════════════════════════════════════"
echo "6️⃣  LINKEDIN"
echo "════════════════════════════════════════"
bash "$SCRIPT_DIR/post_to_linkedin.sh" || echo "⚠️  LinkedIn post requires manual action"
echo ""

echo "✅ MARKETING LAUNCH COMPLETE"
echo "=============================="
echo ""
echo "📊 Next steps:"
echo "   1. Monitor engagement on all channels"
echo "   2. Respond to comments/questions within 2 hours"
echo "   3. Track landing page traffic"
echo "   4. Monitor Gumroad for sales"
echo ""
echo "📁 Full log: $LOG_FILE"

