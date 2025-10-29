# 🔍 Track 1: Autocrop Assessment

**Date:** October 27, 2025  
**Status:** Recording ✅ | Download ✅ | Autocrop ❓  
**User Report:** "It recorded the entire tab"

---

## 📊 **WHAT AUTOCROP DOES**

### **Purpose:**
Automatically crops the recording to focus on specific content instead of the entire tab.

### **Target Elements (Priority Order):**

1. **Storybook Specific:**
   - `iframe#storybook-preview-iframe`
   - `.sb-show-main iframe`
   - `.sb-show-main`
   - `[data-testid="storybook-preview-iframe"]`
   - `[data-testid="storybook-preview"]`
   - `.storybook-preview`
   - `.preview-container`
   - `.gemini-storybook-preview`

2. **Custom Markers:**
   - `[data-aican-canvas]`
   - `[data-book]`

3. **Generic Containers:**
   - `#root`
   - `#app`
   - `main`
   - `#main`
   - `.main`
   - `[role="main"]`

4. **Fallback:**
   - `document.body` (entire page)

---

## 🚨 **WHY AUTOCROP MIGHT NOT WORK**

### **Reason 1: Browser API Support** ⚠️

**Required APIs:**
- `window.CropTarget` (Region Capture API)
- `track.cropTo()` (on video track)

**Browser Support:**
- ✅ Chrome 104+ (flag required)
- ✅ Chrome 109+ (enabled by default)
- ❌ Firefox (not supported)
- ❌ Safari (not supported)

**Check:**
```javascript
// In console
console.log('CropTarget:', typeof window.CropTarget);
// Should show: "function"
// If shows: "undefined" → API not available
```

---

### **Reason 2: No Target Element Found** ⚠️

**What Happens:**
1. Extension searches for Storybook/app elements
2. If none found, falls back to `document.body`
3. Cropping to `body` = entire page (no crop)

**Test Page:** `https://example.com`
- Has no Storybook
- Has no `#root` or `#app`
- Only has `<body>`
- **Result:** Records entire tab ✅ (expected!)

---

### **Reason 3: Cross-Origin Restrictions** 🔒

**Region Capture Limitations:**
- Can't crop to cross-origin iframes
- Can't crop to elements from different domains
- Must be same-origin content

**Example:**
```html
<!-- Can't crop to this iframe -->
<iframe src="https://other-domain.com/storybook"></iframe>

<!-- Can crop to this -->
<iframe src="/local/storybook"></iframe>
```

---

### **Reason 4: Element Validation Failed** ⚠️

**Extension validates elements before cropping:**

```javascript
function isValidCropTarget(element) {
  // Must exist
  if (!element) return false;
  
  // Must be in DOM
  if (!element.isConnected) return false;
  
  // Must have dimensions
  const rect = element.getBoundingClientRect();
  if (rect.width === 0 || rect.height === 0) return false;
  
  // Must be visible
  const style = window.getComputedStyle(element);
  if (style.display === 'none' || style.visibility === 'hidden') return false;
  
  return true;
}
```

**If validation fails:** Skips element, tries next fallback

---

## 🧪 **DIAGNOSIS: CHECK CONSOLE**

### **What to Look For:**

**1. API Support Check:**
```
[AiCan Content] Auto-crop check - track: true cropTo: function CropTarget: function
```
- ✅ `cropTo: function` → API available
- ❌ `cropTo: undefined` → API not supported

**2. Element Search:**
```
[AiCan Content] Auto-crop candidate found: body
```
- If says `body` → No specific element found (falls back to full page)
- If says `iframe#storybook-preview-iframe` → Found Storybook

**3. Crop Attempt:**
```
[AiCan Content] Trying element 1/6: body
[AiCan Content] Creating CropTarget from element 1...
[AiCan Content] CropTarget created, applying crop to element 1...
[AiCan Content] ✅ Auto-crop SUCCESS - applied to element 1: body
```
- ✅ `SUCCESS` → Autocrop applied (but to `body` = full page)
- ❌ `failed` → Autocrop didn't work

**4. Failure Messages:**
```
[AiCan Content] ⚠️ Auto-crop failed (capture continues with full frame):
  Error: NotSupportedError - The crop target is invalid
```
- Shows why autocrop failed

---

## 📊 **ASSESSMENT**

### **Scenario Analysis:**

| Test URL | Has Storybook? | Expected Crop | Actual Behavior |
|----------|----------------|---------------|-----------------|
| `example.com` | ❌ No | Full page | ✅ Full page (correct) |
| Storybook on Chromatic | ✅ Yes | Storybook iframe | ❓ Need to test |
| Gemini Storybook | ✅ Yes | Preview area | ❓ Need to test |
| App with `#root` | ⚠️ Maybe | `#root` div | ❓ Need to test |

---

## 🎯 **NEXT STEPS**

### **1. Check Console Messages**

**During your next recording:**
1. Open browser DevTools (F12)
2. Go to Console tab
3. Click "Start Recording"
4. Look for `[AiCan Content]` messages
5. **Share these lines with me:**
   - "Auto-crop check - track: ... cropTo: ... CropTarget: ..."
   - "Auto-crop candidate found: ..."
   - "Trying element 1/..."
   - "✅ Auto-crop SUCCESS" or "⚠️ Auto-crop failed"

---

### **2. Test on Actual Storybook**

**Try recording these pages:**
- Chromatic Storybook: `https://*.chromatic.com/*`
- Gemini Storybook: `https://gemini.google.com/*`
- Any app with Storybook

**Check if autocrop works on those vs `example.com`**

---

### **3. Verify Browser Support**

**In Chrome console (any page):**
```javascript
console.log({
  CropTarget: typeof window.CropTarget,
  chromeVersion: navigator.userAgent.match(/Chrome\/(\d+)/)?.[1]
});
```

**Expected:**
```
{
  CropTarget: "function",
  chromeVersion: "130" // or higher
}
```

**If `CropTarget: "undefined"`:**
- Browser doesn't support Region Capture API
- Autocrop won't work
- This is expected on Firefox/Safari

---

## ✅ **LIKELY CONCLUSION**

### **Most Probable Scenario:**

**Test page:** `example.com`  
**Has Storybook:** ❌ No  
**Has #root/#app:** ❌ No  
**Fallback:** `document.body`  
**Crop result:** Full page  
**Is this a bug?** ❌ No (expected behavior)

### **Why:**

The extension is **working correctly**! On a page with no Storybook or special elements, it records the full page because there's nothing specific to crop to.

### **To Test Autocrop Properly:**

Test on a **real Storybook page** where autocrop should actually activate.

---

## 🔧 **POTENTIAL IMPROVEMENTS**

### **If Autocrop Isn't Working Where It Should:**

1. **Add More Selectors:**
   ```javascript
   document.querySelector('.your-custom-selector') ||
   document.querySelector('[data-your-app]') ||
   ```

2. **Add Manual Crop Trigger:**
   - Let user right-click element
   - Select "Record this element"
   - Extension crops to that element

3. **Add Visual Indicator:**
   - Show which element will be cropped
   - Before starting recording

4. **Add Fallback Mode:**
   - If autocrop fails
   - Ask user: "Record full page or try again?"

---

## 💯 **SUMMARY**

### **Current Status:**

| Feature | Status | Evidence |
|---------|--------|----------|
| **Recording** | ✅ Works | User confirmed |
| **Download** | ✅ Works | User confirmed |
| **Autocrop on example.com** | ✅ Works as expected | Full page (no Storybook) |
| **Autocrop on Storybook** | ❓ Unknown | Need console logs |

### **Action Items:**

1. **You:** Share console logs from next recording
2. **You:** Test on actual Storybook page
3. **You:** Verify `window.CropTarget` exists
4. **Me:** Analyze logs and recommend fixes if needed

---

## 🎯 **QUESTIONS FOR YOU**

1. **What page did you test on?**
   - Was it `example.com` or a Storybook?

2. **What did you expect?**
   - Full page recording, or cropped to specific element?

3. **Did you see any console messages?**
   - Share `[AiCan Content]` lines if you saw them

4. **Do you want autocrop to work differently?**
   - Should it always crop to something?
   - Should user manually select crop area?

---

**Status:** Awaiting console logs for detailed diagnosis 🔍

---

**Generated:** 2025-10-27T03:20:00Z  
**Evidence Level:** Medium (need console logs for full assessment)  
**Recommendation:** Test on Storybook page + share console output

