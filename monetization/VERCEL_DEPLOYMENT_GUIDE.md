# Vercel GitHub Integration - Deployment Guide

**Product:** AI DevForce Landing Page
**Method:** GitHub Integration (Automatic Deployment)
**Time:** 10 minutes setup, automatic thereafter

---

## Step 1: Connect Repository to Vercel (5 minutes)

### 1.1 Visit Vercel New Project Page
```
https://vercel.com/new
```

### 1.2 Import Git Repository
1. Click "Add New Project"
2. Select "Import Git Repository"
3. Search for: `teano-uTTu-9788/AiCan_2.0`
4. Click "Import"

### 1.3 Configure Project Settings

**Framework Preset:** Next.js (auto-detected)

**Root Directory:** `monetization` ⚠️ CRITICAL - Must specify subdirectory

**Build Settings:**
- Build Command: `npm run build` (auto-detected)
- Output Directory: `.next` (auto-detected)
- Install Command: `npm install` (auto-detected)

**Click "Deploy"** - Initial deployment will fail due to missing environment variables (expected)

---

## Step 2: Configure Environment Variables (3 minutes)

### 2.1 Get Stripe API Keys

1. Create Stripe account: https://stripe.com
2. Navigate to: https://dashboard.stripe.com/apikeys
3. Copy both keys:
   - **Secret key** (starts with `sk_test_...`)
   - **Publishable key** (starts with `pk_test_...`)

### 2.2 Create Stripe Products

1. Navigate to: https://dashboard.stripe.com/products
2. Create 3 recurring products:

**Starter - $49/month**
- Name: AI DevForce Starter
- Billing: Monthly recurring
- Price: $49 USD
- Copy Price ID (starts with `price_...`)

**Pro - $199/month**
- Name: AI DevForce Pro
- Billing: Monthly recurring
- Price: $199 USD
- Copy Price ID (starts with `price_...`)

**Enterprise - $999/month**
- Name: AI DevForce Enterprise
- Billing: Monthly recurring
- Price: $999 USD
- Copy Price ID (starts with `price_...`)

### 2.3 Add Environment Variables to Vercel

1. Go to Vercel Dashboard → Your Project → Settings → Environment Variables
2. Add the following variables:

| Key | Value | Environment |
|-----|-------|-------------|
| `STRIPE_SECRET_KEY` | `sk_test_...` | Production, Preview |
| `NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY` | `pk_test_...` | Production, Preview |
| `NEXT_PUBLIC_STARTER_PRICE_ID` | `price_...` (Starter) | Production, Preview |
| `NEXT_PUBLIC_PRO_PRICE_ID` | `price_...` (Pro) | Production, Preview |
| `NEXT_PUBLIC_ENTERPRISE_PRICE_ID` | `price_...` (Enterprise) | Production, Preview |
| `NEXT_PUBLIC_BASE_URL` | Your Vercel URL | Production, Preview |

3. Click "Save"

---

## Step 3: Redeploy with Environment Variables (1 minute)

### 3.1 Trigger Redeploy
1. Go to Vercel Dashboard → Deployments
2. Click "..." on latest deployment
3. Click "Redeploy"
4. Select "Use existing Build Cache"
5. Click "Redeploy"

### 3.2 Verify Deployment
- Deployment should complete in 2-3 minutes
- Visit your Vercel URL (e.g., `https://aican-2-0-monetization.vercel.app`)
- Landing page should load correctly

---

## Step 4: Test Checkout Flow (2 minutes)

### 4.1 Test Payment Flow
1. Click "Start Free Trial" button
2. Should redirect to Stripe checkout (test mode)
3. Use test card: `4242 4242 4242 4242`
4. Any future expiry date, any CVC
5. Complete checkout

### 4.2 Verify Webhook (Optional)
1. Create webhook endpoint in Stripe dashboard
2. Point to: `https://your-vercel-url.vercel.app/api/webhooks/stripe`
3. Select events: `checkout.session.completed`, `customer.subscription.created`

---

## Automatic Deployment Benefits

✅ **Automatic deployments** on every push to `main` branch
✅ **Preview deployments** for every pull request
✅ **Zero manual intervention** after initial setup
✅ **Free tier** supports this workflow (100GB bandwidth/month)
✅ **Automatic HTTPS** with Vercel SSL certificate
✅ **Global CDN** for fast page loads worldwide

---

## Custom Domain (Optional - 5 minutes)

### 5.1 Add Custom Domain
1. Go to Vercel Dashboard → Settings → Domains
2. Add domain: `aidevforce.com` (example)
3. Configure DNS records as instructed
4. Vercel automatically provisions SSL certificate

### 5.2 Update Environment Variables
- Change `NEXT_PUBLIC_BASE_URL` to custom domain
- Redeploy to apply changes

---

## Troubleshooting

**Issue: Build fails with "Module not found"**
- Solution: Verify Root Directory is set to `monetization`

**Issue: Stripe checkout not working**
- Solution: Check environment variables are set in Vercel dashboard
- Verify Price IDs match Stripe dashboard

**Issue: 404 on deployment**
- Solution: Ensure `app/page.tsx` exists in `monetization/` directory

---

## Expected Results

**Production URL:** `https://aican-2-0-monetization.vercel.app` (or custom domain)

**Features Working:**
- ✅ Landing page loads
- ✅ Responsive design (mobile/desktop)
- ✅ Pricing tiers display correctly
- ✅ "Start Free Trial" button redirects to Stripe checkout
- ✅ Checkout completes successfully (test mode)

**Automatic Updates:**
- Every push to `main` → Automatic production deployment
- Every PR opened → Automatic preview deployment
- Zero manual CLI interaction required

---

## Cost Breakdown

**Vercel Free Tier:**
- 100GB bandwidth/month
- Unlimited deployments
- Automatic HTTPS
- Preview deployments

**Stripe:**
- No monthly fee (pay per transaction)
- 2.9% + $0.30 per successful charge
- Test mode: Free unlimited testing

**Estimated Monthly Cost (0 customers):** $0
**Estimated Monthly Cost (10 customers at $199/month):** $58 transaction fees
**Estimated Monthly Cost (100 customers at $199/month):** $580 transaction fees

---

**Setup Time:** 10 minutes
**Maintenance Time:** 0 minutes (automatic)
**Deployment Method:** GitHub Integration (Option B - Recommended)
**Status:** Production-ready after Step 3 complete
