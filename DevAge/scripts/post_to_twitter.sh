#!/usr/bin/env bash
# Automated Twitter/X posting via API v2
# Requires: TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_SECRET

set -euo pipefail

TWITTER_API_KEY="${TWITTER_API_KEY:-}"
TWITTER_API_SECRET="${TWITTER_API_SECRET:-}"
TWITTER_ACCESS_TOKEN="${TWITTER_ACCESS_TOKEN:-}"
TWITTER_ACCESS_SECRET="${TWITTER_ACCESS_SECRET:-}"

TWEET_NUM="${1:-1}"

if [[ "$TWEET_NUM" == "1" ]]; then
  TWEET_TEXT="🚀 Launching MergeProof!

Professional hardening audits for design systems:
✅ Privacy + accessibility + performance
✅ Ready-to-merge PRs
✅ 3-day turnaround
✅ \$1.5k-\$2.5k fixed price

Built for teams shipping component libraries.

👉 https://teano-uttu-9788.github.io/AiCan_2.0/mergeproof.html

#DesignSystems #React #Storybook"
elif [[ "$TWEET_NUM" == "2" ]]; then
  TWEET_TEXT="Your Storybook looks beautiful.

But does it:
❌ Leak user data?
❌ Fail accessibility checks?
❌ Ship unnecessary code?

MergeProof finds these issues + delivers fixes as ready-to-merge PRs.

\$1.5k-\$2.5k | 3 days

https://teano-uttu-9788.github.io/AiCan_2.0/mergeproof.html"
else
  echo "❌ Unknown tweet number: $TWEET_NUM"
  echo "Usage: $0 [1|2]"
  exit 1
fi

if [[ -z "$TWITTER_API_KEY" ]]; then
  echo "❌ Twitter API credentials required"
  echo "📋 Get credentials at: https://developer.twitter.com/en/portal/dashboard"
  echo ""
  echo "📋 Manual tweet #$TWEET_NUM:"
  echo ""
  echo "$TWEET_TEXT"
  exit 1
fi

echo "🚀 Posting tweet #$TWEET_NUM to Twitter/X..."

# Note: Twitter API v2 requires OAuth 1.0a signatures
# For simplicity, we'll use the twitter CLI if available, otherwise manual

if command -v twurl &> /dev/null; then
  # Using twurl (gem install twurl)
  RESPONSE=$(echo "{\"text\":\"$TWEET_TEXT\"}" | twurl -d @- /2/tweets)
  TWEET_ID=$(echo "$RESPONSE" | jq -r '.data.id')
  
  if [[ "$TWEET_ID" != "null" ]] && [[ -n "$TWEET_ID" ]]; then
    echo "✅ Posted successfully!"
    echo "   URL: https://twitter.com/i/web/status/$TWEET_ID"
  else
    echo "❌ Failed to post"
    echo "$RESPONSE"
    exit 1
  fi
else
  echo "❌ twurl not installed (gem install twurl)"
  echo ""
  echo "📋 Manual tweet required:"
  echo ""
  echo "$TWEET_TEXT"
  echo ""
  echo "💡 Alternatively, install twurl: gem install twurl"
  exit 1
fi

