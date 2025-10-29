# 🚀 Quick Start Guide - AiCan Read v4

## 5-Minute Setup

### Step 1: Install Dependencies

```bash
cd ~/DevAge/aican-read-v4
npm install
```

**Expected output:**
```
added 234 packages in 15s
```

### Step 2: Get Gemini API Key

1. Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Click "Create API Key"
3. Copy the key (starts with `AIza...`)

### Step 3: Configure Environment

```bash
# Create .env.local file
cp .env.example .env.local

# Add your key (replace with your actual key)
echo "GEMINI_API_KEY=AIza..." > .env.local
```

### Step 4: Start Development Server

```bash
npm run dev
```

**Expected output:**
```
▲ Next.js 14.2.11
- Local:        http://localhost:3000
- Environments: .env.local

✓ Ready in 2.3s
```

### Step 5: Test the App

1. Open [http://localhost:3000](http://localhost:3000)
2. Enter a prompt: "A brave bunny on a Halloween adventure"
3. Click "Create My Story"
4. Wait ~20-30 seconds
5. Click "Play" to start narration

**Expected behavior:**
- ✨ Story planning: ~3 seconds
- 🎨 Image generation: ~15 seconds (parallel)
- 🎙️ Audio generation: ~15 seconds (parallel)
- 📖 Auto-advance on audio end

## Deploy to Vercel (Optional)

### Option A: GitHub + Vercel Dashboard

1. Push code to GitHub
2. Go to [vercel.com](https://vercel.com)
3. Click "Import Project"
4. Select your repo
5. Add environment variable:
   - Key: `GEMINI_API_KEY`
   - Value: Your API key
6. Click "Deploy"

### Option B: Vercel CLI

```bash
# Install Vercel CLI
npm i -g vercel

# Login
vercel login

# Deploy
vercel

# Follow prompts, then add environment variable:
vercel env add GEMINI_API_KEY
# Paste your API key when prompted

# Redeploy with environment variable
vercel --prod
```

Your app will be live at: `https://your-project.vercel.app`

## Troubleshooting

### "Module not found"
```bash
# Delete node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

### "GEMINI_API_KEY not set"
```bash
# Verify .env.local exists
cat .env.local

# Should output:
# GEMINI_API_KEY=AIza...

# Restart dev server
npm run dev
```

### "Audio not playing"
- Click the "Play" button (browser autoplay policies)
- Check browser console for errors
- Ensure data URIs are valid

### "No images generated"
- Check API quota at [Google AI Studio](https://aistudio.google.com)
- Fallback SVG placeholders will be used if quota exceeded

## Next Steps

- [ ] Customize prompts in `components/PromptForm.tsx`
- [ ] Adjust visual style in `app/api/generate/route.ts` (line 38)
- [ ] Change voice in `app/api/generate/route.ts` (line 37)
- [ ] Add YouTube upload (see roadmap in README.md)

## Support

- 📖 Full docs: [README.md](./README.md)
- 🐛 Issues: Create an issue in your repo
- 💡 Questions: Check the adversarial assessment document

---

**Happy storytelling! 📚✨**
