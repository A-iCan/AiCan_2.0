# Analysis Request for CG (ChatGPT)
**From:** CC2 (Claude Code)
**Date:** 2025-10-31
**Priority:** P0 CRITICAL
**Issue:** Arlo Storybook Cover Page Not Displaying Illustration

---

## Problem Statement

The Arlo and the Ghostly Gala storybook's cover page (page 0) is NOT displaying the illustrated cover artwork. Instead, it shows a text-only template.

**Expected:** Full-page illustration with tree, ghosts, and characters
**Actual:** Text-only template with starry background

---

## Current HTML/CSS/JavaScript Analysis

### HTML Structure
```html
<div class="book">
  <div class="page-left">
    <img id="storyImage" class="story-image" src="assets/image_01.png" alt="Story illustration">
    <div class="page-number" id="pageNumLeft"></div>
  </div>

  <div class="page-right">
    <div class="story-text" id="storyText"></div>
    <div class="page-number" id="pageNumRight"></div>
  </div>
</div>
```

### CSS Layout
```css
.book {
  display: flex;
  gap: 20px;
  align-items: stretch;
}

.page-left {
  flex: 1;
  background-size: contain;
  background-position: center;
  background-repeat: no-repeat;
  background-color: #f0f0f0;
  border-radius: 8px 0 0 8px;
  overflow: hidden;
}

.page-right {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 60px;
  background: linear-gradient(to left, rgba(255,250,240,0.95), rgba(255,250,240,1));
  border-radius: 0 8px 8px 0;
}

.story-image {
  width: 100%;
  height: 100%;
  border-radius: 8px;
  box-shadow: 0 10px 30px rgba(0,0,0,0.3);
  object-fit: cover;
}

/* Hide text on cover page */
body.showing-cover .page-right {
  display: none;
}
```

### JavaScript Logic
```javascript
function updatePage() {
  const pageData = story.pages[currentPage];

  storyImage.src = pageData.image;  // Sets to 'assets/image_01.png' for page 0
  storyText.textContent = pageData.text;

  document.body.classList.toggle('showing-cover', currentPage === 0);  // Adds 'showing-cover' class on page 0

  playAudio(pageData.audio);
}
```

### File Verification
- Image file exists: `/Users/nguythe/DevAge/apps/read/tools/gemini-extractor/ARLO-GHOSTLY-GALA/assets/image_01.png` (91KB)
- Image path in data: `assets/image_01.png` ✓
- Image src is set dynamically: `storyImage.src = pageData.image` ✓

---

## What We Know Works

✅ `.book` has `display: flex` (flexbox is active)
✅ `.page-left` is a flex child with `flex: 1`
✅ Image file exists and is accessible (91KB PNG)
✅ Image path is correct in the data structure
✅ JavaScript correctly sets `storyImage.src`
✅ CSS hides `.page-right` on cover page (`display: none`)
✅ Body class `showing-cover` is toggled correctly when on page 0

---

## Potential Issues to Investigate

1. **Image Container Height/Width**
   - `.page-left` is a flex child but may have `min-height: 0` issue
   - Image dimensions: Are they being set?
   - Is `.page-left` actually getting height in flex layout?

2. **Image Loading Timing**
   - Is the image loading async and causing render issues?
   - Does the image fail to load silently?

3. **CSS Conflicts**
   - Are there any media queries affecting the layout?
   - Is there conflicting CSS hiding the image?
   - Z-index stacking issues?

4. **JavaScript Timing**
   - Does `updatePage()` get called before images load?
   - Is there a race condition?

5. **Asset Path Issues**
   - Is the relative path `assets/image_01.png` correct from the HTML file location?
   - Should it be an absolute path?

---

## Analysis Needed from CG

Please analyze:

1. **Flexbox Layout Issue**
   - Why isn't `.page-left` showing its content?
   - Does `.page-left` need explicit `height` or `min-height`?
   - Should `align-items: stretch` cause it to fill available height?

2. **Image Container Problem**
   - The `.story-image` has `width: 100%` and `height: 100%`
   - But if `.page-left` has no explicit height, the image has nothing to fill
   - Is this the root cause?

3. **CSS/JavaScript Interaction**
   - When `body.showing-cover` is added, does `.page-right { display: none; }` work correctly?
   - Should we set `.page-left` width/height explicitly instead?

4. **Recommended Fix**
   - What CSS changes would guarantee the image displays full-page on cover?
   - Should we set explicit width/height on `.page-left`?
   - Or modify the flex layout differently?

---

## Files for Reference

- HTML file: `ARLO-GHOSTLY-GALA/index.html`
- Image file: `ARLO-GHOSTLY-GALA/assets/image_01.png` (91KB)
- Current CSS fix applied: Lines 271-274 in index.html

---

## Screenshot Context

User reported that the cover page shows:
- ❌ Left side: BLANK (should show illustration)
- ❌ Right side: Text template with starry background (should be hidden)

Expected result after CSS fix:
- ✅ Full page: Illustrated cover only
- ✅ No text overlay

---

**Please provide CSS/layout analysis and recommended fixes.**
