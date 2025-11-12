#!/usr/bin/env bash
# Automated Reddit submission via API
# Requires: REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USERNAME, REDDIT_PASSWORD

set -euo pipefail

REDDIT_CLIENT_ID="${REDDIT_CLIENT_ID:-}"
REDDIT_CLIENT_SECRET="${REDDIT_CLIENT_SECRET:-}"
REDDIT_USERNAME="${REDDIT_USERNAME:-}"
REDDIT_PASSWORD="${REDDIT_PASSWORD:-}"

SUBREDDIT="${1:-reactjs}"
URL="https://teano-uttu-9788.github.io/AiCan_2.0/mergeproof.html"

if [[ "$SUBREDDIT" == "reactjs" ]]; then
  TITLE="We built a high-end hardening service for Design Systems, delivered as ready-to-merge PRs"
  BODY="Hey r/reactjs! We just launched MergeProof – a professional audit service for React design systems (Storybook, component libraries, etc.).

**What we do:**
- Deep source analysis (privacy, accessibility, performance)
- Deliver fixes as ready-to-merge PRs
- 3-day turnaround, \$1.5k-\$2.5k fixed price

**Why we built it:**
Design systems often have hidden issues that only show up in production. We wanted a service that doesn't just find problems, but delivers production-ready solutions.

Check it out: $URL

Happy to answer questions or hear feedback!"
elif [[ "$SUBREDDIT" == "webdev" ]]; then
  TITLE="Launching MergeProof: Professional hardening audits for design systems"
  BODY="We're launching MergeProof – a service that audits design systems (Storybook, component libraries) and delivers fixes as ready-to-merge PRs.

**What makes it different:**
- Not just screenshots – we analyze source code
- Covers privacy, accessibility, performance
- Fixed price (\$1.5k-\$2.5k), 3-day turnaround
- Delivered as production-ready PRs

Built this after seeing too many design systems with great UX but hidden production issues.

Link: $URL

Would love feedback from the community!"
else
  echo "❌ Unknown subreddit: $SUBREDDIT"
  echo "Usage: $0 [reactjs|webdev]"
  exit 1
fi

if [[ -z "$REDDIT_CLIENT_ID" ]] || [[ -z "$REDDIT_CLIENT_SECRET" ]]; then
  echo "❌ Reddit API credentials required"
  echo "📋 Set up at: https://www.reddit.com/prefs/apps"
  echo ""
  echo "📋 Manual submission for r/$SUBREDDIT:"
  echo "   Title: $TITLE"
  echo "   Body: (see script output)"
  echo ""
  echo "$BODY"
  exit 1
fi

echo "🚀 Posting to r/$SUBREDDIT..."

# Get OAuth token
TOKEN_RESPONSE=$(curl -s -X POST -u "${REDDIT_CLIENT_ID}:${REDDIT_CLIENT_SECRET}" \
  -d "grant_type=password&username=${REDDIT_USERNAME}&password=${REDDIT_PASSWORD}" \
  https://www.reddit.com/api/v1/access_token)

ACCESS_TOKEN=$(echo "$TOKEN_RESPONSE" | jq -r '.access_token')

if [[ "$ACCESS_TOKEN" == "null" ]] || [[ -z "$ACCESS_TOKEN" ]]; then
  echo "❌ Failed to get OAuth token"
  echo "$TOKEN_RESPONSE"
  exit 1
fi

# Submit post
SUBMIT_RESPONSE=$(curl -s -X POST \
  -H "Authorization: bearer $ACCESS_TOKEN" \
  -H "User-Agent: MergeProof-Bot/1.0" \
  -d "sr=$SUBREDDIT&kind=self&title=$TITLE&text=$BODY" \
  https://oauth.reddit.com/api/submit)

POST_URL=$(echo "$SUBMIT_RESPONSE" | jq -r '.json.data.url')

if [[ "$POST_URL" != "null" ]] && [[ -n "$POST_URL" ]]; then
  echo "✅ Posted successfully!"
  echo "   URL: $POST_URL"
else
  echo "❌ Failed to post"
  echo "$SUBMIT_RESPONSE"
  exit 1
fi

