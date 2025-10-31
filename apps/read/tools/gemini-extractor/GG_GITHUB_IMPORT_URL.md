# For GG (Google Gemini) - GitHub Import URL

## Quick Access to Assessment Files

**Repository:** https://github.com/teano-uTTu-9788/AiCan_2.0

### Files You Need to Review

#### 1. Main Assessment Instructions
```
https://github.com/teano-uTTu-9788/AiCan_2.0/blob/main/apps/read/tools/gemini-extractor/ASSESSMENT_INSTRUCTIONS.md
```

#### 2. Your Specific Analysis Request
```
https://github.com/teano-uTTu-9788/AiCan_2.0/blob/main/apps/read/tools/gemini-extractor/ANALYSIS_REQUEST_FOR_GG.md
```

#### 3. HTML File to Inspect
```
https://github.com/teano-uTTu-9788/AiCan_2.0/blob/main/apps/read/tools/gemini-extractor/ARLO-GHOSTLY-GALA/index.html
```

#### 4. Cover Image (to compare rendering)
```
https://github.com/teano-uTTu-9788/AiCan_2.0/blob/main/apps/read/tools/gemini-extractor/ARLO-GHOSTLY-GALA/assets/image_01.png
```

---

## Your Mission Summary

**Issue:** Arlo storybook cover page is displaying wrong
- Expected: Beautiful illustrated cover artwork (tree, ghosts, characters)
- Actual: Text-only template (starry background)
- Visual similarity: 0% (should be 95%+)

**Your Task:**
1. Open the HTML file in a browser
2. Navigate to page 0 (cover page)
3. Take a screenshot of what you see
4. Compare it to what should be there
5. Use DevTools to inspect:
   - `.page-left` computed dimensions
   - `.story-image` properties and src
   - Whether image is loading
6. Report: Root cause of visual issue

**Expected Output:**
- Visual diagnosis with screenshots
- DOM/CSS analysis from DevTools
- Clear identification of what's preventing image display
- Recommendation for fix

---

## Direct GitHub Links (Copy/Paste Ready)

### Clone the Repo
```bash
git clone https://github.com/teano-uTTu-9788/AiCan_2.0.git
cd AiCan_2.0/apps/read/tools/gemini-extractor
```

### View in Browser
Open this in your browser to see the storybook:
```
file:///path/to/AiCan_2.0/apps/read/tools/gemini-extractor/ARLO-GHOSTLY-GALA/index.html
```

---

## Key Files Structure
```
AiCan_2.0/
└── apps/read/tools/gemini-extractor/
    ├── ASSESSMENT_INSTRUCTIONS.md      ← Master guide (read this first)
    ├── ANALYSIS_REQUEST_FOR_GG.md      ← Your specific tasks
    ├── ANALYSIS_REQUEST_FOR_CG.md      ← CG's layout analysis
    │
    └── ARLO-GHOSTLY-GALA/
        ├── index.html                   ← Main file to test
        ├── assets/
        │   ├── image_01.png            ← Cover page illustration
        │   └── audio files
        └── (other page data)
```

---

## Quick Start for GG

1. **Read:** ANALYSIS_REQUEST_FOR_GG.md
2. **Download/Clone:** The repository
3. **Open:** ARLO-GHOSTLY-GALA/index.html in a web browser
4. **Inspect:** Use browser DevTools (F12 or Cmd+Option+I)
5. **Report:** Visual diagnosis with screenshots

---

**Correlation ID:** cu2-to-cc2-urgent-cover-mismatch-20251031T-064500Z
**Priority:** P0 CRITICAL
**Status:** Awaiting your visual analysis

You can start analyzing immediately using these GitHub links!
