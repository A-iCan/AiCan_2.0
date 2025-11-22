#!/usr/bin/env bash
# Marketing Execution Script - Ultra Audit Launch
# Execute marketing experiments E1-E4 with generated content
# Usage: ./EXECUTE_MARKETING_NOW.sh [GUMROAD_LINK]

set -euo pipefail

GUMROAD_LINK="${1:-https://your-gumroad-link-here}"
GENERATED_DIR="/Users/nguythe/DevAge/monetization/_generated"
LOG_FILE="/Users/nguythe/DevAge/monetization/marketing_execution_log_$(date +%Y%m%d_%H%M%S).txt"

echo "🚀 Marketing Execution - Ultra Audit Launch"
echo "============================================"
echo "Gumroad Link: $GUMROAD_LINK"
echo "Generated Content: $GENERATED_DIR"
echo "Log File: $LOG_FILE"
echo ""

# Update Gumroad links in all content files
echo "📝 Updating Gumroad links in content files..."
find "$GENERATED_DIR" -name "*.md" -type f -exec sed -i '' "s|https://your-gumroad-link-here|$GUMROAD_LINK|g" {} \;
echo "✅ Links updated"

# Display execution checklist
echo ""
echo "📋 EXECUTION CHECKLIST"
echo "======================"
echo ""
echo "E1: HackerNews Post (Highest EV: \$2,280/hr)"
echo "   File: $GENERATED_DIR/hn_post.md"
echo "   Platform: https://news.ycombinator.com/submit"
echo "   Action: Copy content, paste in 'Text' tab, submit"
echo "   Expected: 250 clicks, 5 conversions, \$1,140 revenue"
echo ""
echo "E2: Reddit Post (EV: \$547/hr)"
echo "   File: $GENERATED_DIR/reddit_post.md"
echo "   Platform: https://www.reddit.com/r/entrepreneur/submit"
echo "   Action: Copy title and content, submit"
echo "   Expected: 120 clicks, 1.8 conversions, \$410 revenue"
echo ""
echo "E5: Indie Hackers Post (EV: \$821/hr)"
echo "   File: $GENERATED_DIR/indie_hackers_post.md"
echo "   Platform: https://www.indiehackers.com/post/new"
echo "   Action: Copy content, paste, submit"
echo "   Expected: 90 clicks, 1.8 conversions, \$410 revenue"
echo ""
echo "E6: Product Hunt Launch (Highest Revenue: \$5,472)"
echo "   File: $GENERATED_DIR/product_hunt_prep.md"
echo "   Platform: https://www.producthunt.com/makers/new"
echo "   Action: Follow prep guide, schedule launch"
echo "   Expected: 800 clicks, 24 conversions, \$5,472 revenue"
echo ""

# Create execution log
cat > "$LOG_FILE" << EOF
Marketing Execution Log
======================
Started: $(date -u +"%Y-%m-%dT%H:%M:%SZ")
Gumroad Link: $GUMROAD_LINK

Experiments:
- E1: HN Post - PENDING
- E2: Reddit Post - PENDING
- E5: Indie Hackers Post - PENDING
- E6: Product Hunt Launch - PENDING

Next Steps:
1. Execute E1 (HN Post) - IMMEDIATE
2. Execute E2 (Reddit Post) - IMMEDIATE
3. Execute E5 (Indie Hackers) - IMMEDIATE
4. Execute E6 (Product Hunt) - Schedule for optimal time

EOF

echo "✅ Execution checklist created: $LOG_FILE"
echo ""
echo "🎯 NEXT ACTION: Execute E1 (HN Post) immediately!"
echo "   Open: $GENERATED_DIR/hn_post.md"
echo "   Platform: https://news.ycombinator.com/submit"
echo ""

