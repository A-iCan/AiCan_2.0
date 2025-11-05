# 🎮 Blackjack Multiplayer - Quick Start Guide

Get the app running on your desktop and phone in 2 minutes!

---

## 🚀 Option 1: One-Command Start (Recommended)

```bash
./start.sh
```

That's it! The script will:
- ✅ Check for Node.js
- ✅ Install dependencies (first time only)
- ✅ Detect your network IP automatically
- ✅ Start the dev server
- ✅ Print both desktop and phone URLs

### Custom Port
```bash
PORT=5174 ./start.sh
```

---

## 🖥️ Option 2: Manual Commands

### Desktop Only
```bash
# One time
npm ci || npm install

# Start server
npm run dev
```

Open the URL shown in terminal (usually `http://localhost:5173`)

### Desktop + Phone
```bash
# Start server (accessible on network)
npm run dev -- --host --port 5173

# Find your computer's IP
# macOS:
ipconfig getifaddr en0

# Linux:
hostname -I

# Windows (PowerShell):
ipconfig | findstr IPv4
```

On your phone (same Wi-Fi), open: `http://YOUR_COMPUTER_IP:5173`

---

## 📱 Make it Feel Like a Native App

### Desktop (Chrome/Edge)
1. Click the ⋮ menu (top right)
2. **More tools** → **Create shortcut...**
3. Check ✅ **Open as window**
4. Click **Create**

Now you have a standalone app icon!

### iPhone (Safari)
1. Tap the **Share** button (box with arrow)
2. Scroll and tap **Add to Home Screen**
3. Name it "Blackjack" and tap **Add**

### Android (Chrome)
1. Tap the ⋮ menu (top right)
2. Tap **Add to Home screen**
3. Name it "Blackjack" and tap **Add**

---

## 🎯 Features

### What Works Locally
- ✅ Full S17 Basic Strategy
- ✅ Illustrious 18 Deviations
- ✅ Hi-Lo Card Counting
- ✅ Multiplayer Context (see all seats)
- ✅ Real-time Advice
- ✅ Running Count & True Count
- ✅ All hand types (Hard, Soft, Pairs)

### No Internet Required
- ✅ Everything runs in your browser
- ✅ No external API calls
- ✅ Works offline after first load
- ✅ All strategy calculations local

---

## 🔧 Troubleshooting

### Port Already in Use
```bash
PORT=5174 ./start.sh
# or
npm run dev -- --port 5174
```

### Phone Can't Connect
1. **Check Wi-Fi**: Both devices on same network?
2. **Firewall**: Allow Node/terminal through firewall
3. **Try different port**: `PORT=5174 ./start.sh`
4. **Verify IP**: Run `ipconfig getifaddr en0` again

### Build Errors
```bash
# Clean install
rm -rf node_modules package-lock.json
npm install
```

---

## ⚡ Production Build (Faster)

For a static build (loads faster on phone):

```bash
npm run build
npm run preview -- --host --port 5173
```

Then visit `http://YOUR_COMPUTER_IP:5173` on phone.

---

## 🎲 Usage Tips

1. **Start with Basic Strategy**: Use the advice at TC=0 first
2. **Enable Counting**: Turn on "Hi-Lo Count" in settings
3. **Check Deviations**: When TC ≥ +2 or ≤ -1, watch for strategy changes
4. **Multiplayer Context**: See other seats to practice at a full table

---

## 📊 What's Next?

Once you're comfortable with the local app:
- 🌐 Deploy to web (Vercel, Cloudflare Pages)
- 💰 Add monetization (Free tier + Pro subscription)
- 📈 Track usage analytics
- 🎮 Add more training modes

---

## 🆘 Need Help?

**Can't install Node.js?**  
Download from: https://nodejs.org/ (choose LTS version)

**Script won't run?**  
Make it executable: `chmod +x start.sh`

**Still stuck?**  
Check the main README or open an issue on GitHub.

---

**Time to First Play**: < 2 minutes ⚡  
**Cost**: $0 (runs locally) 💰  
**Internet Required**: No (after first npm install) 🚫📡

