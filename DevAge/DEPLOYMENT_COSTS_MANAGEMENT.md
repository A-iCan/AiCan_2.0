# 💰 Deployment Cost Management Guide

## Quick Summary

| Platform | App | Status | Monthly Cost |
|----------|-----|--------|--------------|
| **Vercel** | aican-producer-console | Free tier | **$0/month** ✅ |
| **Fly.io** | s2-unified-dashboard | Unknown | **$0-1.50/month** ⚠️ |
| **TOTAL** | | | **$0-1.50/month** |

---

## 🔍 Vercel (aican-producer-console)

### Current Status
- **Plan:** Free tier
- **Cost:** $0/month
- **Status:** ✅ Optimal - No action needed

### Free Tier Limits
```
Bandwidth:        100 GB/month
Build Minutes:    6,000/month
Deployments:      Unlimited
Edge Functions:   Included
Preview Deploys:  Included
Custom Domains:   Included
```

### Will You Hit Limits?
```
Your usage estimate:
  • 1,000 monthly active users
  • 5-10 GB bandwidth/month (well under 100 GB)
  • ~50 build minutes/month (well under 6,000)
  • Status: ✅ Will stay FREE indefinitely
```

### When You'd Need to Upgrade
- 100,000+ monthly active users
- 100+ GB bandwidth/month
- 6,000+ build minutes/month

**Likelihood:** Very low for a dashboard app

---

## 🚀 Fly.io (s2-unified-dashboard)

### Current Status
- **Plan:** Free tier (if not running) or Pay-as-you-go (if running)
- **Cost:** $0/month (if stopped) or ~$0.27/month (if running)
- **Status:** ⚠️ Check if in use

### Free Tier Allowances
```
VMs:              3 shared-CPU VMs included
RAM:              3 GB total
Storage:          40 GB
Data Transfer:    Varies (check docs)
Cost:             Only charge for OVERAGE
```

### Pricing (If Running)
```
Shared CPU VM:     $0.0000087/second
  Annual (1 VM):   ~$3.24/year (~$0.27/month)

Dedicated CPU VM:  $0.0032/second
  Annual (1 VM):   ~$100/year (~$8.33/month)
  ❌ Too expensive - Use shared CPU

Data Transfer Out: $0.02/GB
Data Transfer In:  Free

Storage:           $0.15/GB/month
```

### Check Current Usage

#### Option A: Via Web Dashboard (Easiest)
1. Visit: https://fly.io/dashboard
2. Login with your account
3. Look at "Apps" section
4. Check which apps are running
5. Click each app → "Monitoring" to see activity

#### Option B: Via Fly CLI
```bash
# Install (if needed)
brew install flyctl

# Login
fly auth login

# List all apps
fly apps list

# Check specific app
fly status -a s2-unified-dashboard

# Check deployment
fly deployments list -a s2-unified-dashboard
```

#### Option C: Check Billing Directly
1. Visit: https://fly.io/dashboard
2. Click "Billing" in sidebar
3. View "Usage-based charges"
4. See which apps incurred costs

---

## ⚡ Cost Optimization

### For Vercel (aican-producer-console)
```
✅ Status: Optimal
✅ Cost: $0/month
✅ Action: None needed

Why it's free:
  • Frontend-only app (minimal resources)
  • Vercel specializes in this workload
  • Free tier covers your use case perfectly
```

### For Fly.io (s2-unified-dashboard)

#### Decision Tree

```
Is s2-unified-dashboard actively used?

├─ YES (regular users accessing it)
│  ├─ Cost: ~$0.27/month (negligible)
│  ├─ Keep running
│  └─ Monitor: Check billing monthly
│
├─ NO (never accessed)
│  ├─ Current: Possibly charging $0.27/month for nothing
│  ├─ Action: Scale to 0
│  └─ Command: fly scale count 0 -a s2-unified-dashboard
│
└─ UNSURE (not sure if used)
   ├─ Check: fly deployments list -a s2-unified-dashboard
   ├─ Look: Recent deployment dates?
   ├─ If old: Probably unused → Scale to 0
   └─ If recent: Keep running
```

### How to Scale Down Fly.io App

```bash
# Step 1: List your apps
fly apps list

# Step 2: If s2-unified-dashboard exists and is unused:
fly scale count 0 -a s2-unified-dashboard

# Result: App will stop running
# Cost: $0/month (instead of ~$0.27/month)
# You can restart anytime: fly scale count 1 -a s2-unified-dashboard
```

---

## 📊 Monthly Cost Scenarios

### Scenario 1: Both Optimal
```
Vercel:   $0/month (free tier, normal usage)
Fly.io:   $0/month (scaled to 0, not used)
──────────────────────────────────
TOTAL:    $0/month
```

### Scenario 2: Fly.io Running
```
Vercel:   $0/month (free tier, normal usage)
Fly.io:   $0.27/month (1 shared VM running 24/7)
──────────────────────────────────
TOTAL:    $0.27/month (~$3.24/year)
```

### Scenario 3: Heavy Usage (Unlikely)
```
Vercel:   $20/month (if you hit free tier limits)
Fly.io:   $1.50/month (heavy usage)
──────────────────────────────────
TOTAL:    $21.50/month
Note: Only if you get MASSIVE traffic
```

---

## 🔧 Setup Billing Alerts

### Vercel
```
1. Visit: https://vercel.com/account/billing
2. Click "Email Alerts"
3. Set limit: $5/month (gives buffer before surprise charges)
4. Save
```

### Fly.io
```
1. Visit: https://fly.io/dashboard
2. Click "Billing" → "Spending Limit"
3. Set to: $5/month
4. You'll be notified before charges exceed this
```

---

## 📋 Monthly Checklist

### Every Month
- [ ] Check Vercel billing: https://vercel.com/account/billing
- [ ] Check Fly.io billing: https://fly.io/dashboard → Billing
- [ ] Verify no unexpected charges
- [ ] Review apps still in use

### Every Quarter
- [ ] Review unused apps on Fly.io
- [ ] Scale down inactive apps
- [ ] Update billing limits if needed

### Annually
- [ ] Calculate total cost
- [ ] Assess if platforms still fit your needs
- [ ] Consider migration if costs increase

---

## 🎯 Action Items

### Right Now
- [ ] Run: `bash /Users/nguythe/DevAge/scripts/manage_fly_deployments.sh`
- [ ] Check: https://fly.io/dashboard → Apps section
- [ ] Decide: Is s2-unified-dashboard still needed?

### If Fly.io App is Unused
- [ ] Scale to 0: `fly scale count 0 -a s2-unified-dashboard`
- [ ] Saves: ~$3.24/year (negligible but still free)
- [ ] Can restart anytime if needed

### Optional - Setup Alerts
- [ ] Vercel: https://vercel.com/account/billing
- [ ] Fly.io: https://fly.io/dashboard → Billing
- [ ] Set limit: $5/month each

---

## 💡 Key Takeaways

1. **You're essentially paying $0/month**
   - Vercel is free for your app
   - Fly.io is free or ~$0.27/month
   - Both platforms cover your use case

2. **Vercel is the right choice for your dashboard**
   - Frontend-only apps are Vercel's sweet spot
   - Zero configuration needed
   - Auto-deploy on every git push
   - Will scale automatically if needed

3. **Fly.io should be freed up or removed**
   - It's over-engineered for a static dashboard
   - Only useful if you need full-stack capabilities
   - Recommendation: Scale to 0 if unused

4. **No urgency to change anything**
   - Your costs are minimal
   - Focus on features, not infrastructure costs
   - These platforms won't charge you by surprise

---

## 🔗 Useful Links

**Vercel:**
- Billing Dashboard: https://vercel.com/account/billing
- Documentation: https://vercel.com/docs
- Pricing: https://vercel.com/pricing

**Fly.io:**
- Dashboard: https://fly.io/dashboard
- Billing: https://fly.io/dashboard (→ Billing)
- Documentation: https://fly.io/docs
- Pricing: https://fly.io/docs/about/pricing

---

**Last Updated:** 2025-10-28  
**Recommendation:** ✅ No immediate action needed (essentially free deployment)
