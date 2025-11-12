# 🔐 Track 2: DevTool Extractor - Authentication Required

**Date:** October 27, 2025  
**Status:** ✅ Extractor functional, ⚠️ Authentication needed

---

## 🧪 **TEST RESULTS**

### ✅ **What Works**

```bash
node extractor.mjs https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba
```

**Results:**
- ✅ Chrome launches successfully
- ✅ CDP connection established
- ✅ Page navigation works
- ✅ DOM extraction (69.9 KB)
- ✅ Performance metrics (36 metrics)
- ✅ Network monitoring (81 requests)
- ✅ JSON output generated
- ⏱️  Duration: 5.12 seconds

### ⚠️ **What Doesn't Work**

- ❌ Story extraction: 0 stories found
- ❌ Reason: Google Sign-In required

**Evidence:**
```html
<a aria-label="Sign in" href="https://accounts.google.com/ServiceLogin...">
  <span class="gb_be">Sign in</span>
</a>
```

---

## 🎯 **AUTOMATION SOLUTIONS**

### **Option 1: Use Chrome User Profile** ⭐ RECOMMENDED FOR MANUAL TESTING

**How it works:**
- Launch Chrome with your existing profile (already signed in to Google)
- Extractor can access authenticated pages

**Implementation:**

```javascript
// Modified extractor.mjs
const chrome = await launch({
  startingUrl: 'about:blank',
  chromePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  userDataDir: '/Users/nguythe/Library/Application Support/Google/Chrome/Default',
  chromeFlags: [
    '--no-headless', // Must be visible to use existing session
    '--disable-gpu',
    '--no-sandbox'
  ]
});
```

**Pros:**
- ✅ Uses existing Google login
- ✅ No additional authentication needed
- ✅ Works immediately

**Cons:**
- ⚠️ Must run in visible mode (not headless)
- ⚠️ Can interfere with your active Chrome session
- ⚠️ Not suitable for fully automated workflows

**Use case:** Manual content generation, one-off extractions

---

### **Option 2: Playwright with Saved Auth State** 🎭 RECOMMENDED FOR AUTOMATION

**How it works:**
1. One-time: Sign in manually, save auth state to file
2. Automation: Load auth state, access authenticated pages

**Implementation:**

```javascript
// Step 1: Save auth (run once)
import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: false });
const context = await browser.newContext();
const page = await context.newPage();

await page.goto('https://accounts.google.com/ServiceLogin');
console.log('🔐 Please sign in manually...');
await page.waitForNavigation(); // Wait for user to sign in

// Save cookies and localStorage
await context.storageState({ path: 'google-auth.json' });
console.log('✅ Auth state saved to google-auth.json');
await browser.close();
```

```javascript
// Step 2: Use auth (automated)
const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({
  storageState: 'google-auth.json' // Load saved auth
});

const page = await context.newPage();
await page.goto('https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba');

// Extract stories
const stories = await page.evaluate(() => {
  const links = document.querySelectorAll('[data-story-id]');
  return Array.from(links).map(el => ({
    id: el.dataset.storyId,
    title: el.textContent.trim()
  }));
});
```

**Pros:**
- ✅ Fully automated after initial setup
- ✅ Works in headless mode
- ✅ Auth state persists across runs
- ✅ No interference with active browser
- ✅ Suitable for batch processing

**Cons:**
- ⚠️ Requires Playwright installation
- ⚠️ Auth state expires (need to re-save periodically)
- ⚠️ One-time manual sign-in required

**Use case:** Batch processing, scheduled extractions, full automation

---

### **Option 3: Chrome Extension Integration** 🔌 RECOMMENDED FOR USER WORKFLOW

**How it works:**
- Use existing AiCan Rec Chrome extension
- User is already signed in to Gemini
- Extension runs in authenticated context

**Implementation:**

```javascript
// Add to chrome-extension/src/content/main.js

async function extractGeminiStorybook() {
  // Detect if we're on a Gemini Storybook page
  if (!window.location.href.includes('gemini.google.com/gem/storybook')) {
    return null;
  }

  // Extract stories from DOM
  const stories = [];
  
  // Find story navigation (adjust selectors based on actual DOM)
  const selectors = [
    '[data-story-id]',
    '[data-item-id]',
    '[href*="?id="]',
    '.story-link',
    '[data-testid*="story"]'
  ];

  for (const selector of selectors) {
    const elements = document.querySelectorAll(selector);
    if (elements.length > 0) {
      elements.forEach(el => {
        stories.push({
          id: el.dataset.storyId || el.dataset.itemId,
          title: el.textContent.trim(),
          url: el.href
        });
      });
      break;
    }
  }

  return stories;
}

// Send to background script
chrome.runtime.sendMessage({
  type: 'GEMINI_STORIES_EXTRACTED',
  stories: await extractGeminiStorybook()
});
```

**Pros:**
- ✅ Uses existing authentication
- ✅ No additional setup
- ✅ Runs in user's context
- ✅ Can trigger recording immediately
- ✅ Best UX for manual workflows

**Cons:**
- ⚠️ Requires user to have extension installed
- ⚠️ Not suitable for server-side automation
- ⚠️ Manual trigger required

**Use case:** Interactive content generation, user-driven workflows

---

### **Option 4: Puppeteer Extra with Stealth Plugin** 🥷

**How it works:**
- Use puppeteer-extra with stealth plugin
- Bypass bot detection
- Automate sign-in flow

**Implementation:**

```javascript
import puppeteer from 'puppeteer-extra';
import StealthPlugin from 'puppeteer-extra-plugin-stealth';

puppeteer.use(StealthPlugin());

const browser = await puppeteer.launch({ headless: true });
const page = await browser.newPage();

// Automate Google sign-in (if credentials are available)
await page.goto('https://accounts.google.com/ServiceLogin');
await page.type('#identifierId', process.env.GOOGLE_EMAIL);
await page.click('#identifierNext');
await page.waitForSelector('#password');
await page.type('#password input', process.env.GOOGLE_PASSWORD);
await page.click('#passwordNext');

// Navigate to Storybook
await page.goto('https://gemini.google.com/gem/storybook/...');
```

**Pros:**
- ✅ Fully automated
- ✅ No manual intervention
- ✅ Works in headless mode

**Cons:**
- ❌ Requires storing credentials (security risk!)
- ❌ Google may block automated sign-ins
- ❌ May trigger 2FA/CAPTCHA
- ❌ Against Google's Terms of Service

**Use case:** ⚠️ NOT RECOMMENDED - Security and TOS concerns

---

## 📋 **RECOMMENDED IMPLEMENTATION PLAN**

### **Phase 1: Manual Testing (Option 1)** - 30 minutes

**Goal:** Extract stories from authenticated Gemini Storybook to validate selectors

**Steps:**

1. **Modify extractor for user profile:**
   ```bash
   cd /Users/nguythe/DevAge/devtool-extractor
   cp extractor.mjs extractor-with-auth.mjs
   ```

2. **Edit `extractor-with-auth.mjs`:**
   - Add `userDataDir: '/Users/nguythe/Library/Application Support/Google/Chrome/Default'`
   - Change `headless: true` to `headless: false`

3. **Run test:**
   ```bash
   node extractor-with-auth.mjs https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba
   ```

4. **Manual sign-in if needed:**
   - Chrome will open
   - Sign in to Google if prompted
   - Wait for extraction to complete

5. **Verify output:**
   - Check `extracted_*.json`
   - Confirm stories > 0

**Success criteria:**
- ✅ Extract ≥1 story
- ✅ Story has valid id, title, url
- ✅ DOM shows Storybook content (not sign-in page)

---

### **Phase 2: Playwright Automation (Option 2)** - 2 hours

**Goal:** Implement fully automated extraction with saved auth

**Steps:**

1. **Install Playwright:**
   ```bash
   npm install --save-dev playwright
   npx playwright install chromium
   ```

2. **Create auth saver (`save-auth.mjs`):**
   ```javascript
   // One-time script to save Google auth
   import { chromium } from 'playwright';

   const browser = await chromium.launch({ headless: false });
   const context = await browser.newContext();
   const page = await context.newPage();

   console.log('🔐 Opening Google sign-in...');
   await page.goto('https://accounts.google.com/ServiceLogin?continue=https://gemini.google.com/');
   
   console.log('⏳ Please sign in manually...');
   console.log('   Press ENTER when done');
   
   // Wait for user input
   await new Promise(resolve => {
     process.stdin.once('data', resolve);
   });

   // Save auth state
   await context.storageState({ path: 'google-auth.json' });
   console.log('✅ Auth saved to google-auth.json');
   
   await browser.close();
   ```

3. **Run auth saver (one time):**
   ```bash
   node save-auth.mjs
   # Sign in when browser opens
   # Press ENTER when done
   ```

4. **Create Playwright extractor (`playwright-extractor.mjs`):**
   ```javascript
   import { chromium } from 'playwright';

   const browser = await chromium.launch({ headless: true });
   const context = await browser.newContext({
     storageState: 'google-auth.json'
   });

   const page = await context.newPage();
   await page.goto('https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba');

   // Wait for Storybook to load
   await page.waitForLoadState('networkidle');

   // Extract stories
   const stories = await page.evaluate(() => {
     // Adjust selectors based on Phase 1 findings
     const links = document.querySelectorAll('[data-story-id], [data-item-id]');
     return Array.from(links).map(el => ({
       id: el.dataset.storyId || el.dataset.itemId,
       title: el.textContent.trim(),
       url: el.href
     }));
   });

   console.log('✅ Extracted', stories.length, 'stories');
   console.log(JSON.stringify(stories, null, 2));

   await browser.close();
   ```

5. **Test automated extraction:**
   ```bash
   node playwright-extractor.mjs
   ```

**Success criteria:**
- ✅ Runs without manual intervention
- ✅ Extract same story count as Phase 1
- ✅ Works in headless mode
- ✅ Auth persists across runs

---

### **Phase 3: Chrome Extension Integration (Option 3)** - 3 hours

**Goal:** Add Gemini Storybook extraction to AiCan Rec extension

**Steps:**

1. **Add detection logic to `src/content/main.js`:**
   ```javascript
   function isGeminiStorybook() {
     return window.location.href.includes('gemini.google.com/gem/storybook');
   }
   ```

2. **Add extraction function:**
   ```javascript
   async function extractGeminiStories() {
     // Use selectors from Phase 1
     const stories = [];
     const links = document.querySelectorAll('[data-story-id]');
     
     links.forEach(el => {
       stories.push({
         id: el.dataset.storyId,
         title: el.textContent.trim(),
         url: el.href
       });
     });
     
     return stories;
   }
   ```

3. **Modify popup.js to show story list:**
   ```javascript
   if (isGeminiStorybook()) {
     const stories = await extractGeminiStories();
     
     // Show UI: "Found 12 stories. Record all?"
     showStoryList(stories);
   }
   ```

4. **Add batch recording:**
   ```javascript
   async function recordAllStories(stories) {
     for (let i = 0; i < stories.length; i++) {
       console.log(`Recording ${i+1}/${stories.length}: ${stories[i].title}`);
       
       // Navigate to story
       await navigateToStory(stories[i].url);
       
       // Start recording
       await startCapture();
       
       // Wait for story to render
       await new Promise(resolve => setTimeout(resolve, 3000));
       
       // Stop recording
       await stopCapture();
       
       // Wait before next story
       await new Promise(resolve => setTimeout(resolve, 1000));
     }
     
     console.log('✅ All stories recorded!');
   }
   ```

**Success criteria:**
- ✅ Extension detects Gemini Storybook pages
- ✅ Popup shows extracted story count
- ✅ "Record All" button works
- ✅ Downloads ZIP with all recordings

---

## 🧪 **TESTING PROTOCOL**

### **Test 1: Manual Inspection (DO THIS FIRST)**

**Goal:** Understand actual Gemini Storybook DOM structure

**Steps:**

1. **Sign in to Gemini:** https://gemini.google.com/
2. **Navigate to Storybook:** https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba
3. **Open DevTools:** F12
4. **Run in Console:**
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

5. **Document findings:**
   - Take screenshot
   - Copy console output
   - Note which selectors work

**Expected output:**
```
selector        | count | sample
----------------|-------|------------------
byDataStoryId   | 0     | undefined
byDataItemId    | 15    | "Button Component"
byHref          | 20    | "Button Component"
...
```

---

### **Test 2: Authenticated Extraction**

**Goal:** Verify extractor works with authentication

**Command:**
```bash
node extractor-with-auth.mjs https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba
```

**Pass criteria:**
- ✅ Chrome opens with your profile
- ✅ Page loads without "Sign in" button
- ✅ Stories extracted > 0
- ✅ Each story has id, title, url

---

### **Test 3: Playwright Automation**

**Goal:** Verify automation works without manual intervention

**Command:**
```bash
node playwright-extractor.mjs
```

**Pass criteria:**
- ✅ Runs headless (no browser window)
- ✅ Completes in <10 seconds
- ✅ Extracts same stories as Test 2
- ✅ No errors in console

---

## 📊 **CURRENT STATUS**

| Task | Status | Owner | ETA |
|------|--------|-------|-----|
| ✅ Extractor functional | DONE | System | - |
| ✅ Authentication required identified | DONE | System | - |
| ⏳ Manual inspection (Test 1) | TODO | User | 10 min |
| ⏳ Document selectors | TODO | User | 5 min |
| ⏳ Create extractor-with-auth.mjs | TODO | System | 15 min |
| ⏳ Test authenticated extraction | TODO | User | 10 min |
| ⏳ Install Playwright | TODO | System | 5 min |
| ⏳ Create save-auth.mjs | TODO | System | 15 min |
| ⏳ Run auth saver (one-time) | TODO | User | 5 min |
| ⏳ Create playwright-extractor.mjs | TODO | System | 30 min |
| ⏳ Test Playwright automation | TODO | User | 10 min |
| ⏳ Integrate with AiCan Rec | TODO | System | 3 hours |

**Total estimated time:** ~5 hours

**Critical path:**
```
Test 1 (manual inspection) → Document selectors → Authenticated extraction → Playwright automation
```

---

## 🎯 **IMMEDIATE NEXT STEP**

**🔬 Manual Inspection Required**

**What you need to do RIGHT NOW:**

1. **Open this URL in Chrome:** https://gemini.google.com/gem/storybook/f4d4dfea5789a6ba
2. **Sign in if needed**
3. **Share screenshot** of what you see
4. **Open DevTools** (F12)
5. **Run the JavaScript** from Test 1 above
6. **Share console output**

**Why this matters:**
- ✅ Tells us exact selectors to use
- ✅ Confirms page structure
- ✅ Validates automation approach
- ✅ Informs all subsequent development

**Once we have this, we can:**
- Build authenticated extractor (15 min)
- Create Playwright automation (30 min)
- Integrate with AiCan Rec (3 hours)
- Full automation pipeline (complete!)

---

**Status:** ⏳ Blocked on manual inspection

**Blocker:** Need actual DOM structure from authenticated Gemini Storybook page

**Resolution:** User runs Test 1 and shares results

---

**Generated:** 2025-10-27T12:10:00Z

