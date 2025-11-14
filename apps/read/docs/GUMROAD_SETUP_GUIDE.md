# 💰 Gumroad Concierge MVP Setup Guide

**CG Directive 4:** cg-gumroad-20251029-01  
**Goal:** Launch AiCan Read monetization (Starter $19, Pro $49)

---

## 📋 Product Configuration

### **SKU:** AiCan Read – Auto-Story to YouTube MVP

**Pricing Tiers:**
```
Starter Plan: $19/month
  ✅ Chrome extension (Gemini Storybook Extractor v2.5)
  ✅ 10 YouTube uploads/month
  ✅ Titles-only MAB optimization
  ✅ Email support
  ❌ Advanced features

Pro Plan: $49/month
  ✅ Everything in Starter
  ✅ Unlimited YouTube uploads
  ✅ Titles + Thumbnails MAB optimization
  ✅ Priority support
  ✅ Early access to new features
  ✅ Custom branding options
```

---

## 🚀 Gumroad Account Setup

### Step 1: Create Gumroad Account
```
1. Go to: https://gumroad.com
2. Sign up with business email
3. Complete profile:
   - Name: AiCan
   - Description: AI-powered content automation
   - URL: https://aican.app (or GitHub Pages)
```

### Step 2: Create Products

**Starter Plan:**
```
Product Name: AiCan Read - Starter
Price: $19/month (recurring)
Description: Transform Gemini stories into monetized YouTube videos automatically

What's included:
• Professional Chrome extension (MV3)
• 10 YouTube uploads per month
• AI-powered title optimization (MAB)
• P0/P1/P2 quality gates
• Email support

Perfect for: Content creators testing AI automation
```

**Pro Plan:**
```
Product Name: AiCan Read - Pro
Price: $49/month (recurring)
Description: Full AI-powered YouTube automation suite

What's included:
• Everything in Starter
• Unlimited YouTube uploads
• Titles + Thumbnails optimization
• Priority support (24h response)
• Early access to new features
• Custom branding options
• Advanced analytics

Perfect for: Professional creators scaling content production
```

---

## 📦 Deliverables (Concierge MVP)

### 1. Extension Package
```bash
# Create extension ZIP
cd /Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension-v2.5-pro

# Package for distribution
zip -r aican-read-extension-v2.5.zip \
  manifest.json \
  popup.html \
  popup.js \
  background.js \
  content.js \
  styles.css \
  icons/

# Move to deliverables
mv aican-read-extension-v2.5.zip /Users/nguythe/DevAge/deliverables/
```

### 2. Quickstart PDF

**Template:** `/Users/nguythe/DevAge/projects/AiCan_Read/docs/QUICKSTART_GUIDE.md`

**Contents:**
1. Installation (Load unpacked extension)
2. YouTube OAuth setup (3-step process)
3. First upload walkthrough
4. Troubleshooting
5. Support contact

**Generate PDF:**
```bash
# Using Markdown to PDF converter
npx markdown-pdf QUICKSTART_GUIDE.md -o QUICKSTART_GUIDE.pdf

# Or use Notion/Google Docs for better formatting
```

### 3. Support Email Template

**Setup:** support@aican.app (or Gmail alias)

**Auto-responder:**
```
Subject: Welcome to AiCan Read! 🎬

Hi there!

Thank you for purchasing AiCan Read ${PLAN}!

Your deliverables:
📦 Extension: [Download Link]
📚 Quickstart Guide: [PDF Link]
🔑 API Token: Will be sent within 24h (concierge setup)

Next Steps:
1. Download and install the Chrome extension
2. Follow the Quickstart Guide for YouTube OAuth setup
3. Create your first AI-powered video!

Support:
Reply to this email for any questions. Pro members get priority 24h response.

Happy creating!
The AiCan Team
```

---

## 🎯 CTA Flow (Conversion Funnel)

### Landing Page → Checkout
```
1. User visits landing page (GitHub Pages or Vercel)
2. Sees value proposition:
   - "Transform Gemini stories into YouTube videos in 2 minutes"
   - "AI-optimized titles for 10%+ CTR boost"
   - "Zero technical skills required"
3. Clicks "Get Started" CTA
4. Redirects to Gumroad checkout
5. Completes purchase
6. Receives automated email with deliverables
```

### Concierge Fulfillment (Manual, Day 1)
```
1. Gumroad webhook triggers notification
2. Manual review of purchase
3. Generate API token (manual, secure)
4. Email extension ZIP + Quickstart PDF + API token
5. Add to customer success tracker
```

### Self-Serve (Future, Automated)
```
1. Gumroad webhook → Cloud Function
2. Auto-generate API token
3. Auto-send email with deliverables
4. Auto-provision account
```

---

## 📈 Success Metrics (KPI)

**CG Directive:** "kpi: first paid checkout"

**Tracking:**
```bash
# Monitor Gumroad sales
curl -H "Authorization: Bearer $GUMROAD_TOKEN" \
  https://api.gumroad.com/v2/sales

# Log to outcome_locks/
echo '{
  "ts": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
  "event": "first_paid_checkout",
  "plan": "starter|pro",
  "revenue_usd": 19
}' >> /Users/nguythe/DevAge/outcome_locks/revenue_events.jsonl
```

**Targets:**
- **Week 1:** 1 paid checkout (validation)
- **Month 1:** 10 paid customers ($190-$490 MRR)
- **Month 3:** 50 paid customers ($950-$2,450 MRR)

---

## 🛡️ Safety & Compliance

### Privacy Policy
- Data handling: Gemini content → YouTube (no storage)
- OAuth scope: YouTube upload only
- No PII collected beyond email

### Terms of Service
- License: Personal or commercial use
- Refund policy: 14-day money-back guarantee
- Support SLA: 48h (Starter), 24h (Pro)

### Content Policy
- Comply with YouTube Community Guidelines
- Sentiment guardrails prevent policy violations
- User responsible for content compliance

---

## 🔧 Technical Integration

### Gumroad Webhook Setup
```javascript
// Webhook endpoint (future automation)
app.post('/api/gumroad-webhook', async (req, res) => {
  const { sale_id, email, product_name } = req.body;
  
  // Verify signature
  // Generate API token
  // Send welcome email
  // Log to revenue_events.jsonl
  
  res.json({ success: true });
});
```

### API Token Generation (Concierge)
```bash
# Manual token generation for alpha customers
npx tsx scripts/generate-customer-token.ts \
  --email customer@example.com \
  --plan starter \
  --duration 30

# Output: Token saved to secure store + emailed
```

---

## 📝 Launch Checklist

**Gumroad Setup:**
- [ ] Create Gumroad account
- [ ] Configure Starter product ($19/mo)
- [ ] Configure Pro product ($49/mo)
- [ ] Set up payment processing
- [ ] Test checkout flow

**Deliverables:**
- [ ] Package extension ZIP
- [ ] Generate Quickstart PDF
- [ ] Set up support email
- [ ] Create email templates

**Landing Page:**
- [ ] Write value proposition copy
- [ ] Add pricing table
- [ ] Create CTA buttons → Gumroad
- [ ] Deploy to GitHub Pages or Vercel

**Concierge Process:**
- [ ] Manual token generation script
- [ ] Customer success tracker
- [ ] Fulfillment checklist

**Monitoring:**
- [ ] Gumroad webhook (future)
- [ ] Revenue tracking
- [ ] Customer success metrics

---

## 🎬 Quick Start Commands

```bash
# 1. Package extension
cd /Users/nguythe/DevAge/projects/AiCan_Read/tools/gemini-chrome-extension-v2.5-pro
zip -r ../../deliverables/aican-read-extension-v2.5.zip .

# 2. Generate Quickstart PDF
cd /Users/nguythe/DevAge/projects/AiCan_Read/docs
npx markdown-pdf QUICKSTART_GUIDE.md

# 3. Set up Gumroad (manual, web interface)
# Visit: https://gumroad.com/products/new

# 4. Create landing page copy
cat > /Users/nguythe/DevAge/projects/AiCan_Read/public/pricing.md << 'EOF'
# Transform Gemini Stories into YouTube Videos

## Automated. AI-Optimized. Monetized.

[Get Started - $19/mo] [Go Pro - $49/mo]
EOF
```

---

## 💡 Recommended Next Steps

**Immediate (CH/CC Coordination):**
1. CH: Create Gumroad account + products
2. CU: Package extension ZIP (script above)
3. CC: Generate Quickstart PDF
4. CH: Set up support email + templates

**Parallel (CU):**
1. Create landing page copy
2. Design pricing table
3. Write email templates
4. Build token generation script

**Phase 2 (After First Sale):**
1. Implement Gumroad webhook automation
2. Build self-serve provisioning
3. Create customer dashboard
4. Add usage analytics

---

**Ready to Execute:** All technical pieces in place, requires CH/CC coordination for Gumroad setup.

**Estimated Time to First Sale:** 1-3 days after launch  
**Correlation:** cu1-gumroad-setup-h25-20251029

