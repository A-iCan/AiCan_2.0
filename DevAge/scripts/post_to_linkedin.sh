#!/usr/bin/env bash
# Automated LinkedIn posting via API
# Requires: LINKEDIN_ACCESS_TOKEN, LINKEDIN_PERSON_URN

set -euo pipefail

LINKEDIN_ACCESS_TOKEN="${LINKEDIN_ACCESS_TOKEN:-}"
LINKEDIN_PERSON_URN="${LINKEDIN_PERSON_URN:-}"

POST_TEXT="We're excited to launch MergeProof – a professional audit service for design systems and component libraries.

After years of seeing beautiful Storybook implementations with hidden privacy, accessibility, and performance issues in production, we built a service that:

✅ Performs deep source analysis (not just visual testing)
✅ Identifies privacy leaks, accessibility gaps, and performance issues
✅ Delivers fixes as ready-to-merge PRs
✅ Provides 3-day turnaround at a fixed price (\$1,500-\$2,500)

MergeProof is built for teams shipping React component libraries, design systems, and Storybook implementations who want production-grade quality without months of internal audits.

Learn more: https://teano-uttu-9788.github.io/AiCan_2.0/mergeproof.html

#DesignSystems #React #Storybook #WebDevelopment #ComponentLibraries"

if [[ -z "$LINKEDIN_ACCESS_TOKEN" ]]; then
  echo "❌ LinkedIn API credentials required"
  echo "📋 Get credentials at: https://www.linkedin.com/developers/"
  echo ""
  echo "📋 Manual LinkedIn post:"
  echo ""
  echo "$POST_TEXT"
  exit 1
fi

echo "🚀 Posting to LinkedIn..."

# Create share on LinkedIn
RESPONSE=$(curl -s -X POST \
  -H "Authorization: Bearer $LINKEDIN_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -H "X-Restli-Protocol-Version: 2.0.0" \
  -d "{
    \"author\": \"$LINKEDIN_PERSON_URN\",
    \"lifecycleState\": \"PUBLISHED\",
    \"specificContent\": {
      \"com.linkedin.ugc.ShareContent\": {
        \"shareCommentary\": {
          \"text\": \"$POST_TEXT\"
        },
        \"shareMediaCategory\": \"NONE\"
      }
    },
    \"visibility\": {
      \"com.linkedin.ugc.MemberNetworkVisibility\": \"PUBLIC\"
    }
  }" \
  https://api.linkedin.com/v2/ugcPosts)

POST_ID=$(echo "$RESPONSE" | jq -r '.id')

if [[ "$POST_ID" != "null" ]] && [[ -n "$POST_ID" ]]; then
  echo "✅ Posted successfully!"
  echo "   Post ID: $POST_ID"
else
  echo "❌ Failed to post"
  echo "$RESPONSE"
  exit 1
fi

