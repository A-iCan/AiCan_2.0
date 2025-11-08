# 🚨 EMERGENCY DIAGNOSTIC

**User reports: "no image or audio"**  
**Despite:** All our fixes claiming to work

---

## 🔍 RUN THIS IN BROWSER CONSOLE NOW

```javascript
// === DIAGNOSTIC SCRIPT ===
console.clear();
console.log('=== AICAN READ DIAGNOSTIC ===\n');

// 1. Check if store exists
const store = window.useStoryStore?.getState?.();
if (!store) {
  console.error('❌ FATAL: Store not found');
  console.log('Window object:', Object.keys(window).filter(k => k.includes('Story') || k.includes('store')));
} else {
  console.log('✅ Store found');
}

// 2. Check manifest
console.log('\n--- MANIFEST CHECK ---');
const manifest = store?.manifest;
console.log('manifest exists:', !!manifest);
console.log('manifest.slides exists:', !!manifest?.slides);
console.log('manifest.slides.length:', manifest?.slides?.length || 0);

if (manifest?.slides?.length > 0) {
  const firstSlide = manifest.slides[0];
  console.log('\n--- FIRST SLIDE ---');
  console.log('id:', firstSlide.id);
  console.log('caption:', firstSlide.caption?.slice(0, 50) + '...');
  console.log('image exists:', !!firstSlide.image);
  console.log('image prefix:', firstSlide.image?.slice(0, 30));
  console.log('image length:', firstSlide.image?.length);
  console.log('audio exists:', !!firstSlide.audio);
  console.log('audio prefix:', firstSlide.audio?.slice(0, 30));
  console.log('audio length:', firstSlide.audio?.length);
} else {
  console.error('❌ manifest.slides is empty or missing');
}

// 3. Check storyPages (old format)
console.log('\n--- STORY PAGES (OLD FORMAT) ---');
const pages = store?.storyPages;
console.log('storyPages exists:', !!pages);
console.log('storyPages.length:', pages?.length || 0);

if (pages?.length > 0) {
  const firstPage = pages[0];
  console.log('\n--- FIRST PAGE ---');
  console.log('text:', firstPage.text?.slice(0, 50) + '...');
  console.log('imageUrl exists:', !!firstPage.imageUrl);
  console.log('imageUrl prefix:', firstPage.imageUrl?.slice(0, 30));
  console.log('audioData exists:', !!firstPage.audioData);
  console.log('audioData prefix:', firstPage.audioData?.slice(0, 30));
}

// 4. Check what viewer is using
console.log('\n--- VIEWER STATE ---');
console.log('currentPage:', store?.currentPage);
console.log('isStoryPlaying:', store?.isStoryPlaying);
console.log('isLoading:', store?.isLoading);

// 5. Check DOM
console.log('\n--- DOM CHECK ---');
const img = document.querySelector('.page-image');
console.log('Image element exists:', !!img);
if (img) {
  console.log('Image src:', img.src?.slice(0, 50));
  console.log('Image complete:', img.complete);
  console.log('Image naturalWidth:', img.naturalWidth);
  console.log('Image naturalHeight:', img.naturalHeight);
}

const audio = document.querySelector('audio');
console.log('Audio element exists:', !!audio);
if (audio) {
  console.log('Audio src:', audio.src?.slice(0, 50));
  console.log('Audio readyState:', audio.readyState);
  console.log('Audio error:', audio.error);
}

// 6. Summary
console.log('\n=== SUMMARY ===');
if (manifest?.slides?.length > 0) {
  console.log('✅ Data exists in manifest.slides');
  if (firstSlide.image && firstSlide.audio) {
    console.log('✅ First slide has image + audio');
    if (!img) {
      console.error('❌ PROBLEM: Data exists but no <img> in DOM');
      console.log('   → Viewer is not rendering manifest.slides');
    } else if (!img.src || img.src === 'about:blank') {
      console.error('❌ PROBLEM: <img> exists but src not set');
      console.log('   → Viewer is not passing data to <img>');
    } else if (img.naturalWidth === 0) {
      console.error('❌ PROBLEM: <img> src set but not loading');
      console.log('   → Image data URI is invalid');
    } else {
      console.log('✅ Image should be displaying!');
    }
  } else {
    console.error('❌ PROBLEM: First slide missing image or audio');
    console.log('   → Normalization failed');
  }
} else {
  console.error('❌ PROBLEM: No data in manifest.slides');
  if (pages?.length > 0) {
    console.log('   → But storyPages exists (old format)');
    console.log('   → Viewer might be using old format');
  } else {
    console.log('   → No data at all - generation failed?');
  }
}

console.log('\n=== END DIAGNOSTIC ===');
```

---

## 📋 AFTER RUNNING DIAGNOSTIC

**Copy the console output and share it with me.**

This will tell us EXACTLY where the problem is:
1. Is the data in the store?
2. Is it in manifest.slides or storyPages?
3. Is the DOM rendering?
4. Where is the break in the chain?

---

## 🎯 POSSIBLE ROOT CAUSES

### **Scenario A: Data Not in Store**
- Normalization failed
- Store update failed
- Wrong state key

### **Scenario B: Data in Store, Not in DOM**
- Viewer not using manifest
- Viewer using wrong state key
- React not re-rendering

### **Scenario C: Data in DOM, Not Displaying**
- Invalid data URI
- CSS hiding elements
- Image/audio decode error

**The diagnostic will tell us which scenario.**

