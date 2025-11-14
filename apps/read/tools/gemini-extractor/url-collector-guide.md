# 📋 URL COLLECTION GUIDE: Get to 73 URLs Fast

**Goal:** Collect 73 Gemini `/share/` URLs for statistical validation  
**Current:** 2 URLs  
**Need:** 71 more  
**Timeline:** As fast as you can create them

---

## 🚀 FASTEST METHOD: Batch Generate in Gemini

### Step 1: Open Multiple Tabs (5 minutes)
```
1. Open 10 Gemini tabs: gemini.google.com
2. In each tab, paste a story prompt
3. Wait for storybooks to generate
4. Copy all share URLs
5. Repeat 7-8 times = 70+ URLs
```

### Step 2: Quick Prompts to Use
```
Tab 1: "Create a children's story about a brave rabbit"
Tab 2: "Write a bedtime story about the moon and stars"
Tab 3: "Tell a story of a young dragon learning to fly"
Tab 4: "Create a tale about a curious cat and a secret garden"
Tab 5: "Write about a friendly bear making forest friends"
Tab 6: "Tell a story of a little bird learning to sing"
Tab 7: "Create a story about an adventurous squirrel"
Tab 8: "Write about a wise owl helping animals"
Tab 9: "Tell a tale of a playful fox exploring"
Tab 10: "Create a story about a gentle deer"
```

### Step 3: Collect URLs
```
1. Each story generates → Click "Share"
2. Copy URL (gemini.google.com/share/XXXXX)
3. Paste into list
4. Repeat 70+ times
```

---

## 📝 WHERE TO PASTE URLs

### Option 1: Add to test-suite.mjs
```javascript
const TEST_URLS = [
  { id: 'test-001', url: 'https://gemini.google.com/share/b3c73940a8ed', status: 'known-success', notes: 'Pipkin et Bao' },
  { id: 'test-004', url: 'https://gemini.google.com/share/YOUR_URL_HERE', status: 'new', notes: '' },
  // Add 70 more...
];
```

### Option 2: Create urls-to-test.txt
```
https://gemini.google.com/share/abc123
https://gemini.google.com/share/def456
https://gemini.google.com/share/ghi789
# ... add 68 more lines
```

### Option 3: Just Paste in Chat
```
Send me all URLs in one message (one per line)
I'll add them to the test framework automatically
```

---

## ⏰ TIME ESTIMATE

### Method 1: Sequential (Manual)
- 1 URL every 2 minutes = **2.5 hours for 71 URLs**

### Method 2: Parallel (10 Tabs)
- 10 URLs every 5 minutes = **35 minutes for 71 URLs** ⭐

### Method 3: Hybrid (Batch + Paste)
- Generate 20 at once = **1 hour total**

**Recommended: Method 2 (parallel tabs)**

---

## 📊 PROGRESS TRACKER

```
Current: 2/73 (3%)
Need: 71 more

Batch 1 (10 URLs): __ minutes
Batch 2 (10 URLs): __ minutes  
Batch 3 (10 URLs): __ minutes
Batch 4 (10 URLs): __ minutes
Batch 5 (10 URLs): __ minutes
Batch 6 (10 URLs): __ minutes
Batch 7 (11 URLs): __ minutes

Total time: ~35-60 minutes
```

---

## 🎯 WHAT HAPPENS AFTER YOU PROVIDE URLs

**Immediate (Automated):**
```bash
# I'll run:
node statistical-test-runner.mjs --run

# Or:
./batch-extract.sh

# Results in 2-3 hours:
- 73 extractions complete
- Success rate calculated
- 95% confidence achieved (if ≥95% success)
- Automation approved or blockers identified
```

---

## 💡 TIPS FOR FAST COLLECTION

1. **Use simple prompts** - Don't overthink it
2. **Open many tabs** - Parallel generation
3. **Copy as you go** - Don't wait to finish all
4. **Send in batches** - I can start testing immediately
5. **Focus on /share/ URLs** - Skip /gem/storybook/

---

## ✅ READY TO START?

**Quick Start:**
1. Open 10 Gemini tabs
2. Paste 10 different story prompts
3. Wait 3 minutes for generation
4. Copy 10 share URLs
5. Send to me
6. Repeat 7 more times
7. Done in 35 minutes!

---

**Let me know when you're ready to start, or just send URLs as you generate them!**

