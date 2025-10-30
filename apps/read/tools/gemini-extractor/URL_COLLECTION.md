# 📋 URL COLLECTION FOR TESTING (Hybrid Approach)

**Goal:** Collect 30+ Gemini storybook URLs for statistical validation

**Current Status:**
- ✅ n=1 complete (b3c73940a8ed)
- ⚠️ n=1 partial (ee1ee8389f2760b3)
- ❌ Need: 28+ more

---

## 🔄 HYBRID APPROACH: Manual + API

### Path A: User-Provided URLs (Real-World)

**Target:** 10-15 URLs

**Please provide Gemini storybook URLs in this format:**

```
https://gemini.google.com/share/XXXXXXXX
https://gemini.google.com/gem/storybook/XXXXXXXX
```

**How to get URLs:**
1. Go to https://gemini.google.com
2. Generate a storybook (or find existing ones)
3. Click "Share" or copy the URL
4. Paste below

**Your URLs (add as many as you can):**

```
# Already tested:
✅ https://gemini.google.com/share/b3c73940a8ed
⚠️ https://gemini.google.com/gem/storybook/ee1ee8389f2760b3

# Add more below (one per line):




```

---

### Path B: API-Generated URLs (Controlled)

**Target:** 15-20 URLs

**Requirements:**
- Gemini API key
- API access to storybook generation endpoint

**To enable API generation:**

```bash
export GEMINI_API_KEY="your-api-key-here"
```

**Status:**
- ❌ API key not detected
- ⏳ Awaiting API key from user

**Once provided, I will:**
1. Generate 15-20 storybooks via API
2. Capture URLs automatically
3. Test all generated stories
4. Compare API vs manual results

---

## 🎯 NEXT STEPS

### Option 1: Provide API Key Now
```bash
# In your terminal:
export GEMINI_API_KEY="your-key"

# Then tell me: "API key set"
```

### Option 2: Provide URLs Now
```
Paste your Gemini storybook URLs:
- https://gemini.google.com/share/URL1
- https://gemini.google.com/share/URL2
- ... (as many as you have)
```

### Option 3: Both!
- Provide API key first (I'll generate 15-20)
- Then add any URLs you have (for diversity)
- Combined dataset = best validation

---

## 📊 TESTING PLAN

Once we have URLs:

1. **Run test-suite.mjs** on all URLs
2. **Track results:**
   - Success count
   - Failure count
   - Partial success count
   - Assets captured per URL
   - Duration per extraction

3. **Calculate statistics:**
   - Success rate with 95% CI
   - Average extraction quality
   - Performance metrics
   - Failure pattern analysis

4. **Update documentation:**
   - Replace "n=1" with "n=X"
   - Add confidence intervals
   - Report honest success rate
   - Document limitations

---

## ⏰ TIMELINE ESTIMATE

**With 10 user URLs + 20 API URLs:**
- API generation: 1 hour
- URL collection: User-dependent
- Testing execution: 2-3 hours (30 URLs × 4-6 min each)
- Analysis: 1 hour
- Documentation: 1 hour
- **Total:** 5-6 hours + user URL collection time

---

## 🚀 READY TO START

**What I need from you:**

**OPTION A:** Gemini API Key
```
export GEMINI_API_KEY="..."
```
Then say: "API key set, start generation"

**OPTION B:** Gemini Storybook URLs
```
Paste URLs here (one per line)
```

**OPTION C:** Both
```
API key + any URLs you have
```

---

**I'm ready! What do you want to provide first?**

