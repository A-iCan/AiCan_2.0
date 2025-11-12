# Deploy to Vercel - Complete Guide

## Prerequisites

- ✅ GitHub account
- ✅ Vercel account (free tier is fine)
- ✅ Gemini API key ([Get one here](https://aistudio.google.com/app/apikey))

---

## Method 1: Vercel Dashboard (Recommended)

### Step 1: Push to GitHub

```bash
cd ~/DevAge/aican-read-v4

# Initialize git (if not already done)
git init
git add .
git commit -m "Initial commit - AiCan Read v4"

# Create repo on GitHub, then:
git remote add origin https://github.com/YOUR_USERNAME/aican-read-v4.git
git branch -M main
git push -u origin main
```

### Step 2: Import to Vercel

1. Go to [vercel.com/new](https://vercel.com/new)
2. Click **Import Git Repository**
3. Select your `aican-read-v4` repository
4. Click **Import**

### Step 3: Configure Environment Variables

In the Vercel import screen:

1. Expand **Environment Variables** section
2. Add:
   ```
   Name: GEMINI_API_KEY
   Value: AIza... (your actual API key)
   ```
3. Click **Add**

### Step 4: Deploy

1. Click **Deploy**
2. Wait 2-3 minutes
3. Click **Visit** to see your deployed app

**Done!** Your app is live at: `https://your-project-name.vercel.app`

---

## Method 2: Vercel CLI

### Step 1: Install Vercel CLI

```bash
npm i -g vercel
```

### Step 2: Login

```bash
vercel login
```

### Step 3: Deploy

```bash
cd ~/DevAge/aican-read-v4

# First deployment (creates project)
vercel

# Follow prompts:
# - Setup and deploy: Yes
# - Which scope: Your account
# - Link to existing project: No
# - Project name: aican-read-v4
# - Directory: ./
# - Override settings: No

# Add environment variable
vercel env add GEMINI_API_KEY

# Paste your API key when prompted
# Select environments: Production, Preview, Development

# Deploy to production
vercel --prod
```

**Done!** Your app is live at the URL shown in terminal.

---

## Post-Deployment Steps

### 1. Test the Deployed App

Visit your Vercel URL and:

1. Enter a prompt: "Barnaby Bunny on Halloween"
2. Click "Create My Story"
3. Verify:
   - ✅ Story text appears
   - ✅ Images appear (or SVG fallbacks)
   - ⚠️ Audio is silent (SDK limitation - see ADVERSARIAL_ASSESSMENT.md)
   - ✅ Auto-advance works (timer-based)

### 2. Custom Domain (Optional)

1. Go to Vercel Dashboard → Your Project → Settings → Domains
2. Add your custom domain (e.g., `storybook.yourdomain.com`)
3. Follow DNS configuration instructions
4. Wait for propagation (~5-10 minutes)

### 3. Enable Analytics (Optional)

1. Go to Vercel Dashboard → Your Project → Analytics
2. Click "Enable Analytics"
3. View usage stats, response times, error rates

---

## Troubleshooting

### ❌ "GEMINI_API_KEY not set"

**Problem**: Environment variable not configured
**Solution**:
```bash
vercel env add GEMINI_API_KEY production
# or via Vercel Dashboard → Settings → Environment Variables
```

### ❌ Build fails with TypeScript errors

**Problem**: Code has compilation errors
**Solution**:
```bash
# Test locally first
npm run build

# Fix errors, then deploy again
vercel --prod
```

### ❌ "Story generation failed"

**Problem**: API key invalid or quota exceeded
**Solution**:
1. Check API key at [Google AI Studio](https://aistudio.google.com)
2. Verify quota limits
3. Check Vercel logs: `vercel logs`

### ❌ Images not loading

**Problem**: API timeout or rate limiting
**Solution**:
1. Reduce number of pages (try 3-5 instead of 8-10)
2. Check Vercel function logs
3. Increase `maxDuration` in `app/api/generate/route.ts` (requires Pro plan for >60s)

---

## Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GEMINI_API_KEY` | ✅ Yes | - | Google Gemini API key |
| `YOUTUBE_CLIENT_ID` | ❌ No | - | For YouTube upload (not yet implemented) |
| `YOUTUBE_CLIENT_SECRET` | ❌ No | - | For YouTube upload (not yet implemented) |
| `YOUTUBE_REFRESH_TOKEN` | ❌ No | - | For YouTube upload (not yet implemented) |

---

## Vercel Limits (Free Tier)

| Resource | Free Tier | Pro Tier |
|----------|-----------|----------|
| Bandwidth | 100 GB/month | 1 TB/month |
| Function executions | 100 GB-hours | 1000 GB-hours |
| Function timeout | 10 seconds | 60 seconds (300s with config) |
| Deployments | Unlimited | Unlimited |
| Team size | 1 | Unlimited |

**Note**: Story generation typically takes 20-30 seconds, which works fine on Free tier.

---

## Monitoring & Logs

### View Real-Time Logs

```bash
# All logs
vercel logs

# Production only
vercel logs --prod

# Follow (tail -f style)
vercel logs --follow
```

### View in Dashboard

1. Go to Vercel Dashboard → Your Project → Functions
2. Click on `/api/generate`
3. View execution logs, errors, response times

---

## Updating the Deployment

### After Making Changes

```bash
cd ~/DevAge/aican-read-v4

# Make your changes
# ...

# Commit
git add .
git commit -m "Your commit message"
git push

# Vercel automatically deploys on push
# Or manually deploy:
vercel --prod
```

---

## Rollback (If Something Breaks)

### Via Dashboard

1. Go to Vercel Dashboard → Your Project → Deployments
2. Find previous working deployment
3. Click **⋯** → **Promote to Production**

### Via CLI

```bash
# List deployments
vercel ls

# Promote specific deployment
vercel promote <deployment-url>
```

---

## Security Best Practices

### ✅ DO

- Store API keys in Vercel environment variables
- Use `.gitignore` to exclude `.env.local`
- Rotate API keys periodically
- Monitor usage and set up alerts

### ❌ DON'T

- Commit API keys to Git
- Share API keys publicly
- Use the same API key across multiple projects
- Expose API keys in client-side code

---

## Cost Estimation

### Free Tier Usage

**Typical story generation**:
- Function executions: ~30 seconds × 100 stories/month = 50 GB-seconds (~0.5% of limit)
- Bandwidth: ~500 KB per story × 100 stories = 50 MB (~0.05% of limit)

**Conclusion**: Free tier is sufficient for personal use and testing.

### When to Upgrade to Pro

- > 1000 story generations per month
- Need longer function timeouts
- Want team collaboration
- Need advanced analytics

---

## Next Steps

1. ✅ Deploy to Vercel
2. ✅ Test deployed app
3. ⚠️ Fix audio TTS (requires SDK upgrade or Cloud TTS API)
4. ⏭️ Implement YouTube upload (see YOUTUBE_UPLOAD_GUIDE.md)
5. ⏭️ Add custom domain
6. ⏭️ Enable analytics

---

## Support

- **Vercel Docs**: [vercel.com/docs](https://vercel.com/docs)
- **Vercel Support**: [vercel.com/support](https://vercel.com/support)
- **Gemini API Docs**: [ai.google.dev](https://ai.google.dev)
- **Project Issues**: Check ADVERSARIAL_ASSESSMENT.md

---

**Status**: Ready for deployment ✅
**Estimated Time**: 10-15 minutes
**Difficulty**: Easy (with this guide)
