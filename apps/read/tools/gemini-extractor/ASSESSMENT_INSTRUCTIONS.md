# ARLO STORYBOOK COVER PAGE FIX - ASSESSMENT INSTRUCTIONS

**Priority:** P0 CRITICAL
**Date:** 2025-10-31
**Status:** AWAITING ANALYSIS FROM CG & GG
**Issue ID:** cu2-to-cc2-urgent-cover-mismatch-20251031T-064500Z

---

## QUICK SUMMARY

The Arlo and the Ghostly Gala storybook has a critical cover page issue:
- **Expected:** Full-page illustrated artwork (Gemini-generated)
- **Actual:** Text-only template
- **Visual Similarity:** 0% (should be 95%+)

We need **BOTH** analyses to fix this:
- **CG (ChatGPT):** HTML/CSS/Flexbox layout analysis
- **GG (Google Gemini):** Visual rendering inspection & DOM analysis

---

## FOR CG (ChatGPT) - Layout & CSS Expert

### Read These Files First
1. **ANALYSIS_REQUEST_FOR_CG.md** - Detailed layout questions
2. **ARLO-GHOSTLY-GALA/index.html** - Lines 27-130 (CSS), 498-520 (JavaScript)

### Your Task: Analyze the CSS/Layout Problem

**File Location:**
`apps/read/tools/gemini-extractor/ARLO-GHOSTLY-GALA/index.html`

**What to Check:**

1. **Flexbox Layout (Lines 27-42)**
   ```css
   .book {
     display: flex;
     gap: 20px;
     align-items: stretch;
   }

   .page-left {
     flex: 1;
   }

   .page-right {
     flex: 1;
   }
   ```
   - Is `flex: 1` on `.page-left` sufficient for it to show content?
   - Does `.page-left` need explicit `height` or `min-height`?
   - Is `align-items: stretch` working correctly?

2. **Image Container (Lines 78-91)**
   ```css
   .page-left {
     background-size: contain;    /* ⚠️ NOTE: This is for background images */
     background-position: center;
     background-repeat: no-repeat;
     overflow: hidden;
     flex: 1;
   }

   .story-image {
     width: 100%;
     height: 100%;
     object-fit: cover;
   }
   ```
   - The image element uses `width: 100%` and `height: 100%`
   - But if `.page-left` doesn't have explicit height, the image has nothing to fill
   - Is this a container sizing issue?

3. **CSS Cover Page Fix (Lines 271-274)**
   ```css
   body.showing-cover .page-right {
     display: none;
   }
   ```
   - This hides the right side, but left side STILL doesn't show the image
   - This suggests the problem is NOT just about hiding the right side
   - The left side has its own rendering issue

### Critical Questions to Answer

1. **Why doesn't `.page-left` display its image content?**
   - Is it a height constraint issue?
   - Is it a flex layout issue?
   - Is there a CSS property preventing display?

2. **What CSS would guarantee the image displays full-page on cover?**
   - Should `.page-left` have explicit `height: 100vh`?
   - Should we change the flexbox layout?
   - Should we add `min-height` constraint?

3. **Is the flexbox layout correct for a two-page spread?**
   - Is `align-items: stretch` causing issues?
   - Should we use `align-items: flex-start` instead?
   - Is the `flex: 1` proportion causing sizing problems?

### Expected Output

Provide:
- **Layout Analysis:** Why the image isn't displaying
- **Root Cause:** What CSS property is preventing display
- **Recommended Fix:** Specific CSS changes needed
- **Implementation Code:** The exact CSS to change/add

---

## FOR GG (Google Gemini) - Visual Analysis Expert

### Read These Files First
1. **ANALYSIS_REQUEST_FOR_GG.md** - Detailed visual inspection tasks
2. Open the HTML file in a browser and inspect the rendering

### Your Task: Analyze the Visual Rendering Problem

**File Location:**
`apps/read/tools/gemini-extractor/ARLO-GHOSTLY-GALA/index.html`

**What to Do:**

1. **Open the HTML file** in a web browser
   - Path: `apps/read/tools/gemini-extractor/ARLO-GHOSTLY-GALA/index.html`
   - Navigate to page 0 (cover page)

2. **Screenshot the current state**
   - Show what's actually rendering
   - Compare it to what should be there

3. **Open DevTools** (F12 or Cmd+Option+I)
   - Inspect the `.page-left` element
   - Check computed width and height
   - Check if image element is present
   - Check if image `src` is set correctly

4. **Check Image Loading**
   - Does the image load successfully?
   - Any 404 errors in console?
   - Check `<img id="storyImage">` properties:
     - Is `src` set to `assets/image_01.png`?
     - Is `width` and `height` computed correctly?
     - Is image failing to display?

5. **Analyze CSS Issues**
   - Inspect `.page-left` computed styles:
     - What is actual width? (should be ~50% of viewport)
     - What is actual height? (should be large, or zero?)
     - Is it `display: flex` child working?
   - Inspect `.story-image` computed styles:
     - Is it `100% x 100%` or something else?
     - Is it constrained by parent?

### Critical Questions to Answer

1. **Is the left side completely blank?**
   - Or is there a broken image icon?
   - Or is there some other visual issue?

2. **What are the computed dimensions?**
   - `.page-left`: actual width × height?
   - `.story-image`: actual width × height?

3. **Is the image loading?**
   - Does browser console show errors?
   - Does inspector show `<img>` element?
   - Is `src` attribute set?

4. **What's preventing the image from displaying?**
   - Container too small?
   - Image path wrong?
   - CSS hiding it?
   - JavaScript issue?

### Expected Output

Provide:
- **Screenshots:** Current vs Expected
- **DOM Analysis:** Image element present? src set? Dimensions?
- **Computed Styles:** What are actual CSS values?
- **Root Cause:** What's preventing image display?
- **Recommendation:** What needs to be fixed?

---

## COMBINED ANALYSIS WORKFLOW

### Step 1: Independent Analysis
- **CG** analyzes the CSS/layout structure
- **GG** analyzes the visual rendering

### Step 2: Compare Findings
- CG's layout analysis + GG's visual inspection = complete picture
- Example: CG says "container needs height" + GG says "width is 0px" = clear issue

### Step 3: Identify Root Cause
- Is it a CSS sizing issue?
- Is it a JavaScript timing issue?
- Is it an image path issue?
- Is it a flexbox constraint issue?

### Step 4: Recommend Fix
- Both analyses point to specific CSS/HTML changes
- CC2 implements based on both recommendations

---

## GITHUB REPO URL

**Repository:** (provided after push)

**Key Files to Review:**
```
apps/read/tools/gemini-extractor/
├── ARLO-GHOSTLY-GALA/
│   ├── index.html              (main HTML with CSS & JS)
│   ├── assets/
│   │   ├── image_01.png        (cover page illustration - 91KB)
│   │   ├── image_02-26.png     (other page images)
│   │   └── audio files
│   └── ... (other page data)
│
├── ANALYSIS_REQUEST_FOR_CG.md       (for ChatGPT)
├── ANALYSIS_REQUEST_FOR_GG.md       (for Google Gemini)
└── ASSESSMENT_INSTRUCTIONS.md       (this file)
```

---

## TECHNICAL CONTEXT

### Current HTML Structure
```html
<div class="book">
  <div class="page-left">
    <img id="storyImage" class="story-image" src="assets/image_01.png">
  </div>

  <div class="page-right">
    <div class="story-text" id="storyText"></div>
  </div>
</div>
```

### What We Know Works
✅ Image file exists (91KB)
✅ Image path is correct
✅ HTML structure is valid
✅ Flexbox is active on `.book`
✅ JavaScript sets image src correctly
✅ CSS hides right side on cover

### What Doesn't Work
❌ Left side is NOT showing the image
❌ Unknown why despite correct setup

---

## TIMELINE

- **Analysis Start:** 2025-10-31
- **Expected CG Response:** Within analysis window
- **Expected GG Response:** Within analysis window
- **CC2 Implementation:** After both analyses received
- **User Verification:** After fix deployed

---

## SUCCESS CRITERIA

Both analyses answer:
1. Why isn't the image displaying? (root cause)
2. What CSS/HTML changes fix it? (specific recommendations)
3. Where exactly to make the changes? (line numbers/selectors)

---

## QUESTIONS?

This is a P0 issue blocking user acceptance of the Arlo storybook.

**Key context:**
- User generated cover page with Gemini (original is beautiful illustrated art)
- Our version shows text-only template instead
- Visual fidelity must return to 95%+ similarity
- Issue is visual, not functional (HTML/data are correct)

---

**Correlation ID:** cu2-to-cc2-urgent-cover-mismatch-20251031T-064500Z
**Created by:** CC2 (Claude Code)
**For:** User acceptance of Arlo storybook
