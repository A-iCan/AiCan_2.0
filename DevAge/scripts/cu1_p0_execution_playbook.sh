#!/bin/bash
# CU1 P0 Execution Playbook
# Complete step-by-step guide to launch MergeProof Audit Service outbound pilot
#
# This script guides you through:
# 1. SendGrid API key setup (5 min)
# 2. LinkedIn account verification (2 min)
# 3. First batch of DMs/emails (10 min execution)
# 4. Event logging (automatic)

set -e

PROJECT_ROOT="/Users/nguythe/AiCan_2.0"
EVENT_LOG="$PROJECT_ROOT/bus/events.jsonl"
SENDGRID_KEY="${SENDGRID_API_KEY:-}"

echo "🚀 CU1 P0 EXECUTION PLAYBOOK"
echo "======================================================================"
echo "Time to execute: ~17 minutes total"
echo ""

# PHASE 1: VERIFY SENDGRID
echo "PHASE 1: SENDGRID SETUP VERIFICATION"
echo "======================================================================"

if [ -z "$SENDGRID_KEY" ]; then
    echo "❌ SENDGRID_API_KEY not set"
    echo ""
    echo "Follow these steps to unblock:"
    echo "1. Go to: https://sendgrid.com/free/"
    echo "2. Create account (free tier: 100 emails/day)"
    echo "3. Settings → API Keys → Create API Key"
    echo "4. Copy the key (format: SG.xxxxxxxxx...)"
    echo ""
    echo "Then run:"
    echo "   export SENDGRID_API_KEY='your_key_here'"
    echo "   source ~/.zshrc  # or ~/.bash_profile"
    echo ""
    echo "Then re-run this script"
    exit 1
else
    echo "✅ SENDGRID_API_KEY found (length: ${#SENDGRID_KEY} chars)"
    if [[ "$SENDGRID_KEY" =~ ^SG\. ]]; then
        echo "✅ Key format looks correct (SG.xxxxxxxxx)"
    else
        echo "⚠️  Key format unusual (expected SG. prefix), but continuing..."
    fi
fi

# PHASE 2: VERIFY LINKEDIN
echo ""
echo "PHASE 2: LINKEDIN ACCOUNT VERIFICATION"
echo "======================================================================"
echo "Before proceeding, manually verify on LinkedIn:"
echo "1. Log in to LinkedIn"
echo "2. Try sending 1 DM to a test account or yourself"
echo "3. Confirm it sends successfully"
echo ""
read -p "✅ Have you verified LinkedIn DM capability? (y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "❌ Please verify LinkedIn first, then re-run this script"
    exit 1
fi
echo "✅ LinkedIn verified"

# PHASE 3: PREPARE DM TEMPLATES
echo ""
echo "PHASE 3: PREPARING DM TEMPLATES"
echo "======================================================================"

DM_TEMPLATE_1="Hi {{name}},

I noticed {{company}} builds {{product_category}}—impressive technical execution.

We've been working on MergeProof: an automated audit service that finds performance issues code reviewers miss. Takes 48 hours, $1,500 flat rate.

Are you the right person to chat about code quality improvements?

{{personalization}}"

EMAIL_TEMPLATE_1="Subject: Code audit—48h turnaround for {{company}}

Hi {{name}},

Most teams discover performance issues in code review. Some miss them until production.

MergeProof is an automated audit service that identifies:
- Hidden performance bottlenecks
- Security gaps in dependencies
- Unnecessary re-renders (React)
- Inefficient database queries

48-hour turnaround. $1,500 flat rate. No retainers.

Works for {{company_type}} (SaaS, fintech, marketplaces).

Want to talk through your biggest code quality risk?

Best,
[Your Name]"

echo "✅ Templates loaded (ready for personalization)"

# PHASE 4: PREPARE LEADS
echo ""
echo "PHASE 4: PREPARING LEAD BATCH"
echo "======================================================================"

LEADS_FILE="$PROJECT_ROOT/DevAge/mergeproof_sales/leads_v1.csv"

if [ ! -f "$LEADS_FILE" ]; then
    echo "❌ ERROR: leads_v1.csv not found at $LEADS_FILE"
    exit 1
fi

LEAD_COUNT=$(tail -n +2 "$LEADS_FILE" | wc -l)
echo "✅ Found $LEAD_COUNT qualified leads in: $LEADS_FILE"
echo ""
echo "First 3 leads (test batch):"
head -n 4 "$LEADS_FILE" | tail -n 3

# PHASE 5: EXECUTION
echo ""
echo "PHASE 5: EXECUTION INSTRUCTIONS"
echo "======================================================================"
echo ""
echo "For each lead, manually:"
echo ""
echo "STEP 1: Open lead on LinkedIn"
echo "STEP 2: Send DM using template (personalize {{placeholders}})"
echo "STEP 3: When sent, log the event:"
echo ""
echo "  Log command (copy/paste this):"
echo "  ---"
echo "  echo '{\"ts\":\"'\"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'\"'\",\"event_type\":\"dm_sent\",\"prospect_id\":\"[LEAD_ID]\",\"created_by\":\"CU1\",\"metrics\":{\"delivery_status\":\"sent\",\"recipient_name\":\"[NAME]\"}}' >> $EVENT_LOG"
echo "  ---"
echo ""
echo "STEP 4: Repeat for 3 more leads (4 total = test batch)"
echo "STEP 5: When you get a reply, log it:"
echo ""
echo "  echo '{\"ts\":\"'\"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'\"'\",\"event_type\":\"reply_received\",\"prospect_id\":\"[LEAD_ID]\",\"created_by\":\"CU1\",\"metrics\":{\"reply_time_hours\":2.0,\"recipient_name\":\"[NAME]\"}}' >> $EVENT_LOG"
echo ""

# PHASE 6: VERIFICATION
echo ""
echo "PHASE 6: VERIFICATION & REPORTING"
echo "======================================================================"
echo ""
echo "After sending first batch (4 DMs), verify setup:"
echo ""
echo "  # Check that event log has your DM events:"
echo "  tail -n 5 $EVENT_LOG"
echo ""
echo "  # Run CC2 monitor to see metrics:"
echo "  python3 $PROJECT_ROOT/DevAge/scripts/cc2_p0_monitor.py"
echo ""
echo "✅ When complete, post to Team Bus Issue #2398:"
echo "   'CU1: Completed test batch of 4 DMs. Logged {{N}} events. Awaiting replies.'"
echo ""
echo "======================================================================"
echo ""
echo "🎯 EXPECTED TIMELINE"
echo "  - Phase 1 (SendGrid): 5 min (done above)"
echo "  - Phase 2 (LinkedIn): 2 min (done above)"
echo "  - Phase 3-4 (Prep): 0 min (done above)"
echo "  - Phase 5 (Send 4 DMs): 10 min"
echo "  - Phase 6 (Verify): 2 min"
echo "  TOTAL: ~17 minutes"
echo ""
echo "======================================================================"
echo ""
read -p "Ready to execute Phase 5? (y/n) " -n 1 -r
echo ""

if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Exiting. Re-run this script when ready to execute."
    exit 0
fi

echo ""
echo "✅ Phase 5 instructions printed above"
echo ""
echo "Next steps:"
echo "1. Send 4 DMs to first 4 leads in leads_v1.csv"
echo "2. For each, run the log command provided above"
echo "3. When done, run CC2 monitor to verify metrics"
echo "4. Post update to Team Bus Issue #2398"
echo ""
echo "🚀 GO EXECUTE!"
