# AiCan Read - Gemini API Key Fix

## Problem
When clicking "Create My Story", users see error: **"Unknown error"**

## Root Cause
Missing `GEMINI_API_KEY` environment variable.

### Error Flow
```
User clicks "Create My Story"
    ↓
Frontend POST to /api/generate with { prompt, pages, ... }
    ↓
Server calls getAI() in lib/gemini.ts:13
    ↓
Line 15-19: Checks process.env.GEMINI_API_KEY
    ↓
❌ NOT SET → Throws: "GEMINI_API_KEY not set. Add it to .env.local: GEMINI_API_KEY=your_key_here"
    ↓
Caught by try-catch in route.ts:165
    ↓
Error message lost → Returns generic "Unknown error"
    ↓
UI displays: "❌ Unknown error"
```

## Solution

### Step 1: Get Google Gemini API Key
1. Go to: https://aistudio.google.com/app/apikeys
2. Click "Create API Key"
3. Select project or create new
4. Copy the generated key

### Step 2: Set Environment Variable

**For Local Development:**
```bash
# Edit .env.local
GEMINI_API_KEY=<paste-your-key-here>

# Restart dev server:
npm run dev
```

**For Vercel Production:**
1. Go to: https://vercel.com/dashboard
2. Select AiCan_Read project
3. Settings → Environment Variables
4. Add new: `GEMINI_API_KEY=<your-key>`
5. Select environments: Production, Preview, Development
6. Save
7. Redeploy (or push new commit to trigger auto-deploy)

### Step 3: Test

**Local Test:**
```bash
# In browser: http://localhost:3000
# Click "Create My Story"
# Enter prompt: "Barnaby Bunny on a cozy Halloween adventure"
# Should now generate storybook (not "Unknown error")
```

**Production Test:**
```bash
# Go to: https://ai-can-read-iyj02rcfb-uttu-9788.vercel.app/
# Click "Create My Story"
# Should generate without error
```

## Expected Behavior After Fix

1. **Planning Phase** (5-10 sec)
   - API calls gemini-2.0-flash-exp with story prompt
   - Returns JSON with title, pages, image/audio prompts

2. **Asset Generation Phase** (15-30 sec)
   - Generates images via Imagen 3.0
   - Generates audio via Gemini TTS (currently fallback WAV)
   - Returns complete story manifest

3. **Display**
   - Shows storybook with:
     - Title
     - Pages with images + text
     - Audio controls (fallback for now)

## Technical Details

### Affected Files
- `lib/gemini.ts` - GoogleGenAI client initialization
- `app/api/generate/route.ts` - Story generation endpoint
- `.env.local` - Development environment variable file

### API Key Models
The code uses `gemini-2.0-flash-exp` (experimental model). If you get errors even with API key set:
- Model may not be available in your region
- May need to upgrade SDK version
- Fallback: Change to `gemini-2.0-flash` (stable, released version)

### Security Notes
- **NEVER commit `.env.local`** (already in .gitignore)
- **NEVER expose API key in client code** - all API calls are server-side
- Store in environment variables only
- Rotate regularly if key is compromised

## Support
If error persists after adding API key:
1. Check: `echo $GEMINI_API_KEY` (should output key)
2. Check: `.env.local` exists with correct format
3. Check: Dev server restarted after adding key
4. Check: Vercel redeployed after adding environment variable
5. Check: No trailing whitespace in key value
