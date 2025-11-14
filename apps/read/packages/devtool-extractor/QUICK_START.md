# 🚀 DevTool Extractor - Quick Start

**Goal:** Extract stories from Gemini Storybook for automation

---

## ✅ **Current Status**

- ✅ Extractor working
- ✅ Chrome integration functional
- ⚠️ Authentication required for Gemini Storybooks

---

## 🔬 **Step 1: Manual Inspection** (DO THIS FIRST)

**You need to do this to tell us how to extract stories:**

1. **Open URL:** https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba

2. **Sign in** if needed

3. **Open DevTools:** Press F12

4. **Run this in Console:**

```javascript
// Find all story-related elements
const candidates = {
  byDataStoryId: document.querySelectorAll('[data-story-id]'),
  byDataItemId: document.querySelectorAll('[data-item-id]'),
  byHref: document.querySelectorAll('[href*="?id="]'),
  byClass: document.querySelectorAll('.story-link, .story-item'),
  byTestId: document.querySelectorAll('[data-testid*="story"]')
};

console.table(
  Object.entries(candidates).map(([key, elements]) => ({
    selector: key,
    count: elements.length,
    sample: elements[0]?.textContent?.trim().substring(0, 50)
  }))
);

// Show first match with all attributes
for (const [key, elements] of Object.entries(candidates)) {
  if (elements.length > 0) {
    console.log(`\n✅ ${key}:`, elements[0]);
    console.log('   Attributes:', Array.from(elements[0].attributes).map(a => `${a.name}="${a.value}"`).join('\n   '));
    break;
  }
}
```

5. **Share:**
   - Screenshot of the page
   - Console output

---

## 🧪 **Step 2: Test Authenticated Extraction**

**Once you close your active Chrome, run this:**

```bash
cd /Users/nguythe/DevAge/devtool-extractor
node extractor-with-auth.mjs https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba
```

**What happens:**
- Chrome opens with your profile (already signed in)
- Extracts stories from the authenticated page
- Saves results to `extracted_*.json`

**Expected:**
- ✅ Stories > 0
- ✅ Each story has id, title, url

---

## 📄 **Files**

| File | Purpose |
|------|---------|
| `extractor.mjs` | Base extractor (no auth) |
| `extractor-with-auth.mjs` | Uses your Chrome profile for authenticated access |
| `indexer.mjs` | File-based extraction (for standard Storybooks) |
| `TRACK_2_STATUS_AUTHENTICATION.md` | Full technical documentation |
| `GEMINI_STORYBOOK_AUTOMATION_PLAN.md` | Automation strategy |

---

## 🎯 **Next Steps After Step 1**

**Once we know the selectors:**

1. **Update extractor** to use correct selectors
2. **Test extraction** gets all stories
3. **Create Playwright version** for full automation
4. **Integrate with AiCan Rec** for one-click recording

**End result:**
```
User provides Gemini Storybook URL
  ↓
Script extracts all stories (automated)
  ↓
Extension records each story (automated)
  ↓
Downloads ZIP with all recordings
```

---

## ⚠️ **Important Notes**

**Authentication:**
- Gemini Storybooks require Google sign-in
- `extractor-with-auth.mjs` uses your existing Chrome session
- You must close all Chrome windows before running
- Alternative: Use Playwright with saved auth (see full docs)

**Troubleshooting:**

**Error: "Chrome is already running"**
→ Close all Chrome windows and try again

**Error: "connect ECONNREFUSED"**
→ Chrome didn't start properly, try again

**Stories: 0**
→ Either not signed in OR selectors don't match
→ Do Step 1 to find correct selectors

---

## 🔗 **Resources**

- [Full Documentation](TRACK_2_STATUS_AUTHENTICATION.md)
- [Automation Plan](GEMINI_STORYBOOK_AUTOMATION_PLAN.md)
- [Test Results](extracted_*.json)

---

**Status:** ⏳ Awaiting Step 1 (manual inspection)

**Estimated time to full automation:** ~4 hours after Step 1 complete

---

**Last updated:** 2025-10-27T12:15:00Z

