# AiCan Read v4 - Gemini Storybook Clone

> **Production-Ready AI Storybook Generator**
>
> Create magical children's storybooks with AI-generated illustrations (Imagen 3) and narration (Gemini TTS)

## 🎯 What This Is

A complete Gemini Storybook clone built with Next.js 14, featuring:

- ✨ **AI Story Planning** - Structured Output (JSON Schema) for deterministic generation
- 🎨 **Image Generation** - Imagen 3 with cohesive style across all pages
- 🎙️ **Text-to-Speech** - Gemini TTS with natural narration
- 📖 **Auto-Advance Viewer** - Audio-driven page transitions
- 🚀 **Vercel-Ready** - Zero-config deployment

## 🏗️ Architecture

### **Flow**
```
User Prompt → Gemini Planning (Structured JSON)
           ↓
    Parallel Asset Generation
    ├─ Images (Imagen 3)
    └─ Audio (Gemini TTS)
           ↓
    OpenStoryManifest
           ↓
    Browser Viewer (auto-advance)
```

### **Tech Stack**
- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **AI**: Google Gemini SDK (`@google/genai`)
- **Deployment**: Vercel

## 🚀 Quick Start

### **1. Clone & Install**

```bash
cd ~/DevAge/aican-read-v4
npm install
```

### **2. Configure API Key**

```bash
# Copy environment template
cp .env.example .env.local

# Add your Gemini API key
# Get one from: https://aistudio.google.com/app/apikey
echo "GEMINI_API_KEY=your_actual_key_here" > .env.local
```

### **3. Run Development Server**

```bash
npm run dev
```

Visit [http://localhost:3000](http://localhost:3000)

### **4. Deploy to Vercel**

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel

# Add environment variable in Vercel dashboard:
# Settings → Environment Variables → GEMINI_API_KEY
```

Or connect your GitHub repo to Vercel for automatic deployments.

## 📁 Project Structure

```
aican-read-v4/
├── app/
│   ├── api/generate/route.ts    # Story generation endpoint
│   ├── layout.tsx               # Root layout
│   ├── page.tsx                 # Home page
│   └── globals.css              # Global styles
├── components/
│   ├── PromptForm.tsx           # Story creation form
│   └── StoryViewer.tsx          # Story display with audio
├── lib/
│   ├── gemini.ts                # Gemini API client
│   ├── schema.ts                # Structured Output schema
│   └── types.ts                 # TypeScript types
├── package.json
├── next.config.mjs
├── tailwind.config.ts
└── tsconfig.json
```

## 🎨 Features

### **Story Planning**
- Structured Output ensures deterministic JSON responses
- Schema-validated story plans (title, pages, metadata)
- Safety filtering for child-appropriate content

### **Asset Generation**
- **Images**: Imagen 3 with cohesive style prompts
- **Audio**: Gemini TTS with SSML support
- **Parallel generation**: All pages processed simultaneously
- **Fallbacks**: SVG placeholders + silent WAV if generation fails

### **Viewer**
- Auto-advance on audio end
- Keyboard navigation (arrow keys, space)
- Progress bar and page indicators
- Responsive design (mobile-friendly)

## 🔧 API Routes

### **POST /api/generate**

Generate a complete storybook.

**Request:**
```json
{
  "prompt": "A brave bunny on a Halloween adventure",
  "pages": 8,
  "voice": "CLOUD_TTS_JOURNEY",
  "readingLevel": "K"
}
```

**Response:**
```json
{
  "title": "Barnaby's Halloween Adventure",
  "author": "Gemini",
  "createdAt": "2025-10-28T...",
  "slides": [
    {
      "id": "1",
      "text": "Once upon a time...",
      "image": "data:image/png;base64,...",
      "audio": "data:audio/wav;base64,...",
      "durationSec": 4.2
    }
  ]
}
```

## 🐛 Troubleshooting

### **"GEMINI_API_KEY not set"**
- Ensure `.env.local` exists with your API key
- Restart dev server after adding environment variables

### **"No images/audio generated"**
- Check API quota at [Google AI Studio](https://aistudio.google.com)
- Verify API key has access to Imagen & TTS models
- Fallbacks (SVG + silent WAV) will be used if generation fails

### **"Audio not playing"**
- Click "Play" button (browser autoplay policies require user interaction)
- Check browser console for errors
- Ensure audio data URIs are valid

## 📊 Performance

- **Story planning**: ~2-5 seconds
- **Asset generation**: ~15-30 seconds for 8 pages (parallel)
- **Total time**: ~20-35 seconds for complete storybook

## 🔒 Security

- ✅ API key stored server-side only (never exposed to browser)
- ✅ Server-side generation (Vercel serverless functions)
- ✅ Content safety filtering enabled by default

## 🎯 Roadmap

- [ ] YouTube upload integration
- [ ] Story editing/remixing
- [ ] Multi-language support
- [ ] Custom voice training
- [ ] Export to PDF/ePub

## 📝 Critical Fixes from v3

### **Bug 1: API Key Exposure**
- ❌ **Before**: `process.env.API_KEY` in browser
- ✅ **After**: `process.env.GEMINI_API_KEY` server-side only

### **Bug 2: Audio Format Mismatch**
- ❌ **Before**: Custom PCM decoder (failed with WAV/MP3)
- ✅ **After**: `<audio>` element with WAV data URIs

### **Bug 3: React Version Conflict**
- ❌ **Before**: React 19 CDN + npm React (brittle)
- ✅ **After**: React 18 via npm (stable)

## 📖 References

Based on adversarial assessment from:
- `ai_can_read_v_3_adversarial_assessment_vercel_ready_webapp_next.md`

Architecture follows:
- [Google Gemini Structured Output](https://ai.google.dev/gemini-api/docs/structured-output)
- [Imagen 3 API](https://ai.google.dev/gemini-api/docs/imagen)
- [Gemini TTS](https://ai.google.dev/gemini-api/docs/models/gemini#gemini-2.0-flash-exp)

## 📚 Documentation

Complete documentation is available in the [`docs/`](docs/) directory:

- **[Quick Start Guide](docs/guides/quickstart.md)** - Get started in 5 minutes
- **[Deployment Guide](docs/guides/deployment.md)** - Deploy to Vercel
- **[E2E Testing](docs/guides/e2e-testing.md)** - End-to-end testing instructions
- **[YouTube Upload Guide](docs/guides/youtube-upload.md)** - Upload storybooks to YouTube
- **[Reports](docs/reports/)** - Assessment and test reports
- **[Archive](docs/archive/)** - Historical documentation and completed status reports

## 🤝 Contributing

Issues and PRs welcome! This is a production-ready foundation for AI storybook generation.

## 📄 License

MIT

---

**Built with ❤️ by the AiCan Team**

Powered by Google Gemini AI • Images by Imagen 3 • Narration by Gemini TTS
