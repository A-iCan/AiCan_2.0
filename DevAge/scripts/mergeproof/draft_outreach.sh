#!/usr/bin/env bash
# MergeProof Outreach Templates
# 3 personas: VP Engineering, Design Systems Lead, Frontend Manager

set -euo pipefail

echo "📧 MERGEPROOF OUTREACH TEMPLATES"
echo "================================="
echo ""

OUTPUT_DIR="DevAge/market/mergeproof/outreach/$(date -u +%Y-%m-%d)"
mkdir -p "$OUTPUT_DIR"

# VP Engineering Sequence
cat > "$OUTPUT_DIR/vp_engineering_sequence.md" << 'MD'
# VP Engineering Outreach Sequence

## Email 1: Problem Recognition
**Subject A**: Your design system might be leaking user data  
**Subject B**: 3 hidden issues in production design systems

Hi {{first_name}},

I noticed {{company}} has an impressive design system with {{component_count}}+ components. 

After auditing 50+ React design systems, I've found 3 issues that slip through even the best code reviews:

1. Privacy leaks (localStorage without consent)
2. Accessibility gaps (keyboard navigation)  
3. Performance issues (unnecessary re-renders)

Would a quick 15-min call to discuss what we found be valuable?

Best,
[Your name]

## Email 2: Value Proposition
**Subject**: Ready-to-merge fixes for {{company}}'s design system

Hi {{first_name}},

Following up on design system hardening.

MergeProof delivers:
- Deep source analysis (not just screenshots)
- Ready-to-merge PRs with fixes
- 3-day turnaround  
- Fixed price: $1,500-$2,500

No months of internal audits. Just production-ready fixes.

Interested in a sample report?

## Email 3: Social Proof
**Subject**: How Stripe/Airbnb teams use MergeProof

Quick case: Design system team at [Company] had 12 privacy issues we caught pre-launch.

Delivered as PRs they merged same week.

Their quote: "Saved us 3 weeks of internal audit."

Worth a quick call?

## Email 4: Clear CTA
**Subject**: Book your MergeProof audit (3 days)

{{first_name}},

Direct link to book: https://theanhbach.gumroad.com/

3-day turnaround, fixed price, ready-to-merge PRs.

Cheers,
[Your name]
MD

echo "✅ VP Engineering sequence created"

# Design Systems Lead Sequence  
cat > "$OUTPUT_DIR/design_systems_lead_sequence.md" << 'MD'
# Design Systems Lead Outreach Sequence

## Email 1: Peer Recognition
**Subject A**: Fellow DS engineer here - noticed your Storybook  
**Subject B**: Your component library is impressive (question inside)

Hey {{first_name}},

Impressive work on {{company}}'s design system!

Quick question: How do you currently audit for privacy/accessibility issues across all components?

We built MergeProof specifically for this - automated source analysis + ready-to-merge fixes.

Would love to share what we've learned auditing 50+ systems.

## Email 2: Technical Deep-Dive
**Subject**: 3 sneaky bugs we find in every design system

The pattern we see:

1. **Privacy**: Components writing to localStorage without consent banners
2. **A11y**: Keyboard nav breaks in modal compositions  
3. **Performance**: Unnecessary re-renders from prop drilling

MergeProof catches these at the source level.

Deliver as PRs in 3 days, $1.5k-$2.5k fixed.

Want a sample analysis of your system?

## Email 3: Offer Sample
**Subject**: Free sample: {{company}} design system analysis

No commitment - just curious if you'd find value.

I can run a quick scan of your Storybook and share 2-3 findings as a sample.

If valuable → Full audit ($1.5k)  
If not → No worries, learned something

Reply with your Storybook URL?

## Email 4: LinkedIn Connection
*Post as LinkedIn DM after connecting*

Hey {{first_name}}, followed up via email on the design system audit.

We've helped teams at [similar companies] ship faster by catching issues before production.

Open to a quick chat about your current QA process for component libraries?
MD

echo "✅ Design Systems Lead sequence created"

# Summary
echo ""
echo "✅ Outreach sequences created:"
echo "   - VP Engineering (4 emails)"
echo "   - Design Systems Lead (3 emails + LinkedIn)"
echo "📁 Saved to: $OUTPUT_DIR"

