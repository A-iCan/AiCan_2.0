# 🤖 Gemini Storybook Automation Plan

**Date:** October 27, 2025  
**Target:** https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba  
**Goal:** Automated story extraction

---

## 🚨 **KEY FINDING**

**Gemini Storybook uses non-standard structure:**
- ❌ No `index.json` (standard Storybook v8+)
- ❌ No `iframe.html` (standard Storybook viewer)
- ❌ No `sb.json` or `stories.json` (legacy formats)

**Implication:** Standard file-based extraction won't work. Need browser-based extraction.

---

## 🎯 **AUTOMATION STRATEGY**

### **Option 1: Chrome DevTools Protocol (CDP)** ⭐ RECOMMENDED

**Use `extractor.mjs` with authenticated browser session:**

```javascript
// Launch Chrome with user data (preserves Google login)
const chrome = await chromeLauncher.launch({
  userDataDir: '/Users/nguythe/Library/Application Support/Google/Chrome',
  startingUrl: 'https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba'
});

// Connect via CDP
const client = await CDP({ port: chrome.port });

// Extract stories from DOM
const stories = await extractStoriesFromDOM(client);
```

**Pros:**
- ✅ Works with authentication
- ✅ Can access full DOM
- ✅ Can interact with dynamic content
- ✅ Can take screenshots

**Cons:**
- ⚠️ Requires Chrome to be installed
- ⚠️ Slower than file-based extraction
- ⚠️ Needs user to be logged in

---

### **Option 2: Playwright/Puppeteer** 🎭

**Use browser automation:**

```javascript
import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: false });
const context = await browser.newContext({
  // Use existing Chrome session with Google login
  storageState: 'auth.json'
});

const page = await context.newPage();
await page.goto('https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba');

// Wait for Storybook to load
await page.waitForSelector('[data-testid="storybook-preview-iframe"]');

// Extract story list
const stories = await page.evaluate(() => {
  // Extract from Storybook sidebar or navigation
  return Array.from(document.querySelectorAll('.story-link')).map(el => ({
    id: el.dataset.id,
    title: el.textContent,
    url: el.href
  }));
});
```

**Pros:**
- ✅ More modern API
- ✅ Better documentation
- ✅ Can save auth state

**Cons:**
- ⚠️ Additional dependency
- ⚠️ Larger package size

---

### **Option 3: Browser Extension (AiCan Rec Integration)** 🔌

**Use existing AiCan Rec extension:**

```javascript
// Content script in Gemini Storybook page
function extractStories() {
  const stories = [];
  
  // Find story navigation (adjust selectors based on actual DOM)
  const links = document.querySelectorAll('[data-story-id]');
  
  links.forEach(link => {
    stories.push({
      id: link.dataset.storyId,
      title: link.textContent,
      url: link.href
    });
  });
  
  return stories;
}

// Send to background script
chrome.runtime.sendMessage({
  type: 'STORIES_EXTRACTED',
  stories: extractStories()
});
```

**Pros:**
- ✅ No additional setup
- ✅ Uses existing authentication
- ✅ Can run in background
- ✅ Integrates with recording workflow

**Cons:**
- ⚠️ Limited by extension permissions
- ⚠️ Needs user to have extension installed

---

## 🏗️ **IMPLEMENTATION PLAN**

### **Phase 1: Manual Inspection** (15 min)

**Understand Gemini Storybook structure:**

1. Open in browser: https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba
2. Open DevTools (F12)
3. Inspect DOM structure
4. Find story navigation elements
5. Document selectors

**Questions to answer:**
- Where are story links located?
- What data attributes exist?
- How is navigation structured?
- Is it a standard Storybook or custom UI?

---

### **Phase 2: CDP Extraction Script** (1 hour)

**Create `gemini-extractor.mjs`:**

```javascript
#!/usr/bin/env node
import chromeLauncher from 'chrome-launcher';
import CDP from 'chrome-remote-interface';

async function extractGeminiStories(url) {
  // Launch Chrome with user profile
  const chrome = await chromeLauncher.launch({
    userDataDir: '/Users/nguythe/Library/Application Support/Google/Chrome/Default',
    startingUrl: url,
    chromeFlags: ['--disable-gpu', '--no-sandbox']
  });

  try {
    const protocol = await CDP({ port: chrome.port });
    const { Page, Runtime } = protocol;

    await Page.enable();
    await Runtime.enable();

    // Navigate to Storybook
    await Page.navigate({ url });
    await Page.loadEventFired();

    // Wait for Storybook to load (adjust timeout as needed)
    await new Promise(resolve => setTimeout(resolve, 3000));

    // Extract stories from DOM
    const { result } = await Runtime.evaluate({
      expression: `
        (function() {
          // Adjust selectors based on actual DOM structure
          const stories = [];
          
          // Try multiple selector patterns
          const selectors = [
            '[data-story-id]',
            '[data-testid="story-link"]',
            '.story-item',
            '[href*="?id="]'
          ];
          
          for (const selector of selectors) {
            const elements = document.querySelectorAll(selector);
            if (elements.length > 0) {
              elements.forEach(el => {
                stories.push({
                  id: el.dataset.storyId || el.dataset.id,
                  title: el.textContent.trim(),
                  url: el.href || el.dataset.url
                });
              });
              break;
            }
          }
          
          return stories;
        })()
      `
    });

    return result.value;

  } finally {
    await chrome.kill();
  }
}

// Usage
const url = process.argv[2] || 'https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba';
const stories = await extractGeminiStories(url);
console.log(JSON.stringify(stories, null, 2));
```

---

### **Phase 3: Integration with AiCan Rec** (2 hours)

**Add extraction to extension:**

1. **Content script detects Gemini Storybook**
2. **Extracts story list automatically**
3. **Presents list to user for recording**
4. **Records each story sequentially**

**Flow:**
```
User opens Gemini Storybook
  ↓
Extension detects page
  ↓
Extracts story list (5-10 seconds)
  ↓
Shows popup: "Found 12 stories. Record all?"
  ↓
User clicks "Record All"
  ↓
Extension records each story
  ↓
Downloads ZIP with all recordings
```

---

### **Phase 4: Automation Script** (1 hour)

**Create batch processor:**

```bash
#!/bin/bash
# batch-extract.sh

URLS=(
  "https://gemini.google.com/gem/storybook/abc123"
  "https://gemini.google.com/gem/storybook/def456"
  "https://gemini.google.com/gem/storybook/ghi789"
)

for url in "${URLS[@]}"; do
  echo "Processing: $url"
  node gemini-extractor.mjs "$url" > "output/$(echo $url | md5).json"
  sleep 2  # Rate limiting
done

echo "✅ Extraction complete!"
```

---

## 🧪 **TESTING PROTOCOL**

### **Test 1: Manual Inspection**

**Steps:**
1. Open https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba in Chrome
2. Sign in if needed
3. Open DevTools (F12)
4. Run in Console:
   ```javascript
   // Find story elements
   document.querySelectorAll('[data-story-id], [href*="?id="], .story-item')
   ```
5. Document what you find

**Expected:**
- ✅ Find story navigation elements
- ✅ Identify selectors
- ✅ Confirm DOM structure

---

### **Test 2: CDP Extraction**

**Steps:**
1. Run: `node gemini-extractor.mjs https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba`
2. Verify extracted stories
3. Check for completeness

**Expected:**
- ✅ Extract ≥10 stories
- ✅ Each story has id, title, url
- ✅ URLs are valid

---

### **Test 3: H0M Validation**

**Hypothesis:** "Can extract ≥90% of visible stories"

**Test:**
1. Manually count stories in browser
2. Run extractor
3. Compare counts
4. Calculate: `extracted / total × 100%`

**Pass:** ≥90% success rate

---

## 📊 **CURRENT STATUS**

| Task | Status | Time Estimate |
|------|--------|---------------|
| Manual inspection | ⏳ TODO | 15 min |
| Document selectors | ⏳ TODO | 15 min |
| Create gemini-extractor.mjs | ⏳ TODO | 1 hour |
| Test extraction | ⏳ TODO | 30 min |
| Integrate with AiCan Rec | ⏳ TODO | 2 hours |
| Create automation script | ⏳ TODO | 1 hour |
| Run H0M validation | ⏳ TODO | 30 min |

**Total Time:** ~5.5 hours

---

## 🎯 **IMMEDIATE NEXT STEP**

**Manual Inspection (DO THIS NOW):**

1. Open https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba
2. **Share screenshot** of what you see
3. Open DevTools Console
4. Run this:
   ```javascript
   // Find all potential story elements
   const candidates = {
     byDataStoryId: document.querySelectorAll('[data-story-id]'),
     byHref: document.querySelectorAll('[href*="?id="]'),
     byClass: document.querySelectorAll('.story-item, .story-link'),
     byTestId: document.querySelectorAll('[data-testid*="story"]'),
     all: document.querySelectorAll('*')
   };
   
   console.log('Story element candidates:', candidates);
   
   // Show results
   Object.entries(candidates).forEach(([key, elements]) => {
     console.log(`${key}: ${elements.length} elements`);
     if (elements.length > 0 && elements.length < 50) {
       console.log('Sample:', elements[0]);
     }
   });
   ```
5. **Share the console output**

**This will tell us exactly how to extract stories!**

---

## 💡 **WHY THIS MATTERS**

**Once we know the DOM structure:**
- ✅ Can extract automatically
- ✅ Can integrate with AiCan Rec
- ✅ Can batch process multiple Storybooks
- ✅ Can build full automation pipeline

**Use case:**
```
User provides Gemini Storybook URL
  ↓
Script extracts all stories (automated)
  ↓
Extension records each story (automated)
  ↓
Outputs ZIP with all recordings
  ↓
Ready for distribution/showcase
```

---

## 📋 **DELIVERABLES**

**After implementation:**

1. ✅ `gemini-extractor.mjs` - Extraction script
2. ✅ `batch-extract.sh` - Batch processor
3. ✅ Integration with AiCan Rec extension
4. ✅ H0M validation results (≥90% pass rate)
5. ✅ Documentation for users

---

**Status:** ⏳ Awaiting manual inspection results

**Next:** User shares screenshot + console output from Gemini Storybook page

---

**Generated:** 2025-10-27T06:30:00Z


