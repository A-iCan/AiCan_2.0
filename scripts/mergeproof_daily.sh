#!/usr/bin/env bash
#
# mergeproof_daily.sh
# Helper script to generate personalized cold email DRAFTS from a small CSV.
# It DOES NOT send email. You still review and send manually.
#
# Usage:
#   ./scripts/mergeproof_daily.sh DevAge/mergeproof_sales/leads_seed.csv template_name
#
# template_name: broken_window | peer_review | short_brusque

set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo "Usage: $0 <leads_csv> <template_name>" >&2
  echo "Templates: broken_window | peer_review | short_brusque" >&2
  exit 1
fi

LEADS_CSV="$1"
TEMPLATE="$2"

if [ ! -f "$LEADS_CSV" ]; then
  echo "Leads CSV not found: $LEADS_CSV" >&2
  exit 1
fi

# Skip header, read each line
tail -n +2 "$LEADS_CSV" | while IFS=',' read -r PROSPECT_NAME COMPANY ROLE EMAIL HOMEPAGE_URL NOTED_ISSUE; do
  # Skip empty lines
  [ -z "$PROSPECT_NAME" ] && continue
  
  echo "=============================================="
  echo "DRAFT for: $PROSPECT_NAME <$EMAIL> at $COMPANY"
  echo "Template: $TEMPLATE"
  echo ""

  case "$TEMPLATE" in
    broken_window)
      cat << MSG
Subject: ${COMPANY} checkout flow (time-sensitive)

${PROSPECT_NAME},

I was reviewing ${COMPANY}'s site and noticed ${NOTED_ISSUE} on ${HOMEPAGE_URL}. This kind of issue typically hurts conversion on mobile and Core Web Vitals.

I don't send PDF reports. I run MergeProof: I fix these issues and ship a ready-to-merge PR in 72 hours, covering performance, accessibility, and basic privacy checks.

Would you be open to seeing the before/after data and proposed diff?

– [Your Name]
Lead Engineer, MergeProof
MSG
      ;;

    peer_review)
      cat << MSG
Subject: PR help for ${COMPANY}'s frontend performance/a11y

${PROSPECT_NAME},

I was looking at ${COMPANY}'s frontend and noticed ${NOTED_ISSUE}. It's the kind of thing that usually ends up as a "someday" ticket in the backlog.

Instead of adding another ticket, I'd like to clear it.

I run MergeProof: a focused audit delivered as a ready-to-merge PR. I handle Lighthouse CI, a11y fixes, and basic privacy/config cleanup so your team can stay on features.

Would it be helpful if I send you a short writeup and a proposed PR structure?

– [Your Name]
ScientificDevOps, MergeProof
MSG
      ;;

    short_brusque)
      cat << MSG
Subject: ${COMPANY} merge request?

${PROSPECT_NAME},

Noticed ${NOTED_ISSUE} on ${HOMEPAGE_URL}.

I fix issues like this and deliver the actual PR within 3 days for a flat fee.

Worth a 5-minute chat?

– [Your Name]
MergeProof
MSG
      ;;

    *)
      echo "Unknown template: $TEMPLATE" >&2
      echo "Valid templates: broken_window | peer_review | short_brusque" >&2
      exit 1
      ;;
  esac

  echo ""
  echo ""
done
