# DevAge - AiCan Read Project

**Status:** Active Development  
**Last Updated:** October 27, 2025

---

## 🎯 Project Overview

DevAge is a multi-track project focused on design system tooling and AI-powered content creation. The project consists of three main tracks:

1. **Track 1: AiCan Rec Extension** - Chrome extension for recording Storybook demos
2. **Track 2: MergeProof** - Design system hardening audits delivered as pull requests  
3. **Track 3: AiCan Read** - AI-powered children's story generator (Gemini Storybook clone)

---

## 📊 Current Status

For detailed current status, see **[STATUS.md](./STATUS.md)** (Single Source of Truth)

### Quick Status:

| Track | Status | Revenue Potential | Timeline |
|-------|--------|-------------------|----------|
| **Track 1** | ⚠️ Submitted to CWS | $29-$249/license | 2-4 weeks |
| **Track 2** | 🚨 Testing failures | $1,500-$2,500/audit | 1-2 weeks (after fixes) |
| **Track 3** | 🚨 API broken | Lead generation | 7 minutes (env var fix) |

---

## 📁 Project Structure

```
DevAge/
├── chrome-extension/          # Track 1: AiCan Rec Extension
│   ├── manifest.json          # MV3 configuration
│   ├── popup.html/js          # Extension UI
│   └── src/background/sw.js   # Service worker
│
├── devtool-extractor/         # Track 2: DevTool Extractor (CDP-based)
│   ├── extractor.mjs          # Main extraction script
│   └── indexer.mjs            # Story index builder
│
├── projects/AiCan_Read/       # Track 3: AiCan Read App
│   ├── src/components/        # React components
│   ├── api/generateStory.js   # Serverless function (Gemini API)
│   └── vercel.json            # Deployment config
│
├── serverless/                # Shared serverless functions
│   ├── api/                   # API endpoints
│   ├── public/                # Static pages
│   │   ├── mergeproof.html    # MergeProof landing page
│   │   └── privacy.html       # Privacy policy
│   └── vercel.json            # Vercel configuration
│
├── marketing/                 # Marketing materials by track
│   ├── track_1_extension/     # Extension marketing
│   ├── track_2_mergeproof/    # MergeProof marketing (Carbon DS PRs)
│   └── track_3_aicanread/     # AiCan Read marketing
│
├── scripts/                   # Automation scripts
├── docs/                      # Documentation
│   └── mergeproof.html        # MergeProof landing (GitHub Pages)
│
├── bus/                       # Agent communication bus
├── outcome_locks/             # Validation results
├── archive/                   # Deprecated files
│   └── deprecated_20251027/   # Recent archive
│
├── STATUS.md                  # **SINGLE SOURCE OF TRUTH**
├── GG_LATEST.md               # Team progress tracker
└── README.md                  # This file
```

---

## 🚀 Quick Start

### For Development:

```bash
# Clone repository
git clone https://github.com/teano-uTTu-9788/AiCan_2.0.git
cd AiCan_2.0/DevAge

# Track 1: Chrome Extension (Local Testing)
cd chrome-extension
# Load unpacked extension in Chrome

# Track 2: DevTool Extractor
cd devtool-extractor
npm install
node extractor.mjs <storybook-url>

# Track 3: AiCan Read App
cd projects/AiCan_Read
npm install
npm run dev
```

### For Deployment:

See deployment guides in each track's directory.

---

## 📖 Key Documents

### Current Status:
- **[STATUS.md](./STATUS.md)** - Complete 3-track status (SSOT)
- **[GG_LATEST.md](./GG_LATEST.md)** - Team progress & coordination

### Technical Documentation:
- **[chrome-extension/DEV_MODE_INSTRUCTIONS.md](./chrome-extension/DEV_MODE_INSTRUCTIONS.md)** - Extension local testing
- **[devtool-extractor/README_EXTRACTOR.md](./devtool-extractor/README_EXTRACTOR.md)** - DevTool Extractor guide
- **[projects/AiCan_Read/README.md](./projects/AiCan_Read/README.md)** - AiCan Read app documentation

### Process Documentation:
- **[SOP_v13.md](./SOP_v13.md)** - Standard Operating Procedures
- **[.cursorrules](./.cursorrules)** - AI agent coordination rules

---

## 🔧 Active Development

### P0 Blockers:

1. **Track 3 API Timeout** - Missing `GEMINI_API_KEY` in Vercel (7 min fix)
2. **Track 2 Script Mismatch** - Harmonize dry-run & canary validation (2-4 hours)
3. **Track 1 Tab Detection** - Awaiting user debug info (30 min fix after logs)

### Recent Changes:

- **Oct 27, 2025** - Project reorganization & archiving
- **Oct 26, 2025** - Renamed "Ultra Audit" → "MergeProof"
- **Oct 26, 2025** - Track 2 validation testing (mixed results)
- **Oct 25, 2025** - Extension v1.2.1 submitted to CWS

---

## 💰 Revenue Model

| Track | Product | Pricing | Status |
|-------|---------|---------|--------|
| **Track 1** | Extension License (Personal) | $29 | ⏳ Awaiting CWS approval |
| **Track 1** | Extension License (Team) | $99 | ⏳ Awaiting CWS approval |
| **Track 1** | Extension License (Pro) | $249 | ⏳ Awaiting CWS approval |
| **Track 2** | MergeProof Audit (Standard) | $1,500 | 🚨 Infrastructure fixes needed |
| **Track 2** | MergeProof Audit (Rush) | $2,500 | 🚨 Infrastructure fixes needed |
| **Track 3** | AiCan Read (Free) | $0 | 🚨 API broken |
| **Track 3** | AiCan Read (Premium) | TBD | 📝 Planned |

**Current MRR:** $0  
**Potential MRR:** $86,700/month (conservative estimates when all tracks operational)

---

## 🤝 Contributing

This is a private development project. For questions or collaboration inquiries:

**Email:** theanhbach@gmail.com  
**GitHub:** https://github.com/teano-uTTu-9788/AiCan_2.0

---

## 📄 License

Proprietary - All Rights Reserved

---

## 🗂️ Archive Policy

Deprecated files are moved to `archive/deprecated_YYYYMMDD/` directories to maintain a clean project structure while preserving history.

Latest archive: **[archive/deprecated_20251027/](./archive/deprecated_20251027/)**

Files are archived when:
- Superseded by newer analysis
- Coordination tasks completed
- Marketing materials outdated (e.g., "Ultra Audit" → "MergeProof")
- Status reports no longer current

---

## 📞 Support

For technical issues or questions:

- **Documentation:** Check track-specific README files
- **Status:** See [STATUS.md](./STATUS.md)
- **Contact:** theanhbach@gmail.com

---

**Last Updated:** October 27, 2025  
**Project Status:** Active Development (3 tracks in progress)

