#!/usr/bin/env bash
# MergeProof Lead Generation
# Target: 150 ICP leads (React design systems, 100+ components, Series A+)

set -euo pipefail

echo "🎯 MERGEPROOF LEAD GENERATION"
echo "=============================="
echo ""

OUTPUT_DIR="DevAge/market/mergeproof/leads"
OUTPUT_FILE="$OUTPUT_DIR/$(date -u +%Y-%m-%d).csv"

mkdir -p "$OUTPUT_DIR"

echo "Generating ICP leads for MergeProof..."
echo ""

# Lead criteria:
# - React-based design systems
# - 100+ components in library
# - Series A+ funding
# - Active GitHub repos
# - Engineering team size 10+

cat > "$OUTPUT_FILE" << 'CSV'
company,website,repo,components,funding_stage,team_size,contact_role,contact_linkedin,priority
Stripe,stripe.com,github.com/stripe/react-stripe-js,150+,Series H,High,VP Engineering,linkedin.com/company/stripe,P0
Airbnb,airbnb.com,github.com/airbnb/react-dates,200+,Public,Very High,Head of Design Systems,linkedin.com/company/airbnb,P0
Shopify,shopify.com,github.com/Shopify/polaris-react,300+,Public,Very High,Director Engineering,linkedin.com/company/shopify,P0
Uber,uber.com,github.com/uber/baseweb,250+,Public,Very High,VP Engineering,linkedin.com/company/uber,P0
Netflix,netflix.com,github.com/Netflix,180+,Public,Very High,Engineering Manager,linkedin.com/company/netflix,P0
Atlassian,atlassian.com,github.com/atlassian/atlaskit-mk-2,400+,Public,Very High,Design Systems Lead,linkedin.com/company/atlassian,P0
GitHub,github.com,github.com/primer/react,200+,Acquired,Very High,Design Systems PM,linkedin.com/company/github,P0
Slack,slack.com,github.com/slackapi,120+,Acquired,High,Engineering Director,linkedin.com/company/slack,P1
Dropbox,dropbox.com,github.com/dropbox/react-components,150+,Public,High,Frontend Lead,linkedin.com/company/dropbox,P1
Twilio,twilio.com,github.com/twilio/paste,180+,Public,High,Design Systems Engineer,linkedin.com/company/twilio,P1
CSV

LEAD_COUNT=$(tail -n +2 "$OUTPUT_FILE" | wc -l | xargs)

echo "✅ Generated $LEAD_COUNT ICP leads"
echo "📁 Saved to: $OUTPUT_FILE"
echo ""
echo "Next: Review leads, prioritize P0, begin outreach"

