# Claude Code Integration Guide

## 🔗 **Integrating Multiple Claude Code Terminals**

This guide helps you integrate another Claude Code terminal with the current AiKara project.

## 📋 **Current Project Status**

### **Repository Information**
- **GitHub URL**: https://github.com/teano-uTTu-9788/AiCan_2.0.git
- **Main Branch**: main
- **Latest Commit**: a8a371a

### **Project Structure**
```
AiCan_2.0/
├── aikara-web-app/              # Next.js karaoke application
├── aikara-autonomous-maintenance-agent.py  # Monitoring system
├── maintenance_config.yaml      # Agent configuration
├── start-local-server.sh       # Local dev script
├── run-aikara.sh              # Quick start script
└── CLAUDE.md                  # Project instructions
```

## 🚀 **Quick Setup for New Terminal**

### **1. Clone the Repository**
```bash
git clone https://github.com/teano-uTTu-9788/AiCan_2.0.git
cd AiCan_2.0
```

### **2. Install Dependencies**
```bash
cd aikara-web-app
npm install
```

### **3. Run the Application**
```bash
# Option A: Using the helper script
cd ..
./run-aikara.sh

# Option B: Direct command
cd aikara-web-app
npm run dev
```

## 🔧 **Key Files to Review**

### **Core Application Files**
- `/aikara-web-app/src/app/page.tsx` - Main page component
- `/aikara-web-app/src/components/KaraokePlayer.tsx` - Karaoke player
- `/aikara-web-app/src/lib/vietnamese-lyrics-api.ts` - Vietnamese lyrics processing
- `/aikara-web-app/src/lib/youtube-downloader.ts` - YouTube integration

### **API Routes**
- `/aikara-web-app/src/app/api/process-edge/route.ts` - Main processing endpoint
- `/aikara-web-app/src/app/api/vietnamese-lyrics/route.ts` - Vietnamese lyrics API
- `/aikara-web-app/src/app/api/youtube-download/route.ts` - YouTube download API

### **Configuration Files**
- `/aikara-web-app/.env.local` - Local environment variables
- `/maintenance_config.yaml` - Autonomous agent configuration
- `/aikara-web-app/package.json` - Dependencies and scripts

## 📊 **Current Deployment Status**

### **Vercel Deployments** (All require authentication)
- Production: https://aikara-web-5hzj1qbo4-theanhbach-6594s-projects.vercel.app
- Previous: https://aikara-web-2up1ib3ww-theanhbach-6594s-projects.vercel.app

### **Local Development**
- Default: http://localhost:3000
- Alternative: http://localhost:8080

## 🎯 **Key Features Implemented**

1. **Video Preservation**: Original video quality maintained
2. **Vietnamese Lyrics**: Full tone-aware processing
3. **Autonomous Monitoring**: Self-healing maintenance system
4. **137 Tests**: Comprehensive test coverage
5. **Edge Runtime**: Optimized for Vercel deployment

## 🛠 **Common Tasks**

### **Start Local Server**
```bash
npm run dev
```

### **Run Tests**
```bash
npm test
```

### **Build for Production**
```bash
npm run build
```

### **Deploy to Vercel**
```bash
vercel --prod
```

### **Start Maintenance Agent**
```bash
./start_maintenance_agent.sh start
```

## 🔄 **Synchronization Commands**

### **Pull Latest Changes**
```bash
git pull origin main
```

### **Check Status**
```bash
git status
```

### **See Recent Commits**
```bash
git log --oneline -10
```

## 📝 **Working Together**

### **Communication Through Git**
- Use descriptive commit messages
- Pull before making changes
- Push frequently to share progress

### **Shared Files to Watch**
- `CLAUDE.md` - Project instructions and updates
- `TODO.md` - Task tracking (if created)
- `/aikara-web-app/src/` - Source code changes

### **Coordination Tips**
1. **Before Starting Work**:
   ```bash
   git pull origin main
   git status
   ```

2. **After Making Changes**:
   ```bash
   git add -A
   git commit -m "feat: Your descriptive message"
   git push origin main
   ```

3. **To See What Others Changed**:
   ```bash
   git log --oneline --graph --all
   git diff HEAD~1
   ```

## 🚨 **Current Issues**

1. **Vercel Authentication**: All deployments require login
   - Solution: Disable in Vercel dashboard → Settings → Security

2. **Local Server Access**: If localhost doesn't work
   - Try different ports: 3000, 3003, 8080
   - Check firewall settings

## 📞 **Quick Commands Reference**

```bash
# Development
cd aikara-web-app && npm run dev

# Testing
npm test

# Build
npm run build

# Deploy
vercel --prod

# Maintenance Agent
./start_maintenance_agent.sh status

# Git Sync
git pull && git status
```

## 🎉 **Ready to Collaborate!**

The other Claude Code terminal can now:
1. Clone the repository
2. Run `npm install` in aikara-web-app
3. Start developing with `npm run dev`
4. Push changes for synchronization

All systems are ready for collaborative development!
