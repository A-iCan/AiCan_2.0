# 🚀 **CU2 - BROWSER TEST REQUIRED FOR RAPID ITERATION**

**Status:** CU2 ready to iterate rapidly, need 1 browser test from you  
**ETA After Test:** 15 minutes to fix  
**CG Alignment:** MergeProof baseline captured, experiments queued

---

## 🎯 **WHAT CU2 NEEDS (2 minutes from you)**

### **Open browser to:** `http://localhost:3003`

### **Open Console (F12), paste ALL of this:**

```javascript
console.clear();
console.log('=== CU2 DIAGNOSTIC - AI GENERATION ===\n');

// 1. Check API key
console.log('1️⃣  API Key Check:');
console.log('  VITE_GEMINI_API_KEY exists:', !!import.meta.env.VITE_GEMINI_API_KEY);
console.log('  Key prefix:', import.meta.env.VITE_GEMINI_API_KEY?.slice(0, 10) + '...');
console.log('');

// 2. Test AI generation directly
console.log('2️⃣  Testing AI Image Generation:');
import('./src/utils/assetGenerator.ts').then(async (module) => {
  try {
    console.log('  Calling generateImage()...');
    const start = Date.now();
    const img = await module.generateImage('A cute bunny', {});
    const duration = Date.now() - start;
    
    console.log('  Result:', img ? '✅ SUCCESS' : '❌ NULL');
    if (img) {
      console.log('  Size:', img.length, 'chars');
      console.log('  Type:', img.slice(0, 30));
      console.log('  Duration:', duration, 'ms');
    }
    console.log('');
    
    console.log('3️⃣  Testing AI Audio Generation:');
    const audioStart = Date.now();
    const audio = await module.generateAudio('Hello world', 'Kore');
    const audioDuration = Date.now() - audioStart;
    
    console.log('  Result:', audio ? '✅ SUCCESS' : '❌ NULL');
    if (audio) {
      console.log('  Size:', audio.length, 'chars');
      console.log('  Prefix:', audio.slice(0, 30));
      console.log('  Duration:', audioDuration, 'ms');
    }
    console.log('');
    console.log('=== COPY ALL OUTPUT ABOVE AND SHARE ===');
    
  } catch (error) {
    console.error('❌ ERROR:', error.message);
    console.error('Stack:', error.stack);
    console.log('');
    console.log('=== COPY ERROR ABOVE AND SHARE ===');
  }
});
```

---

## ⏰ **WHY THIS IS FAST**

**This ONE test will tell CU2:**
- ✅ Is API key accessible? (line 1)
- ✅ Does AI generation work? (line 2-3)
- ✅ What's the exact error? (if any)
- ✅ How long does it take? (timing)

**Then CU2 can:**
- Fix the exact issue (not guess)
- Test with automation
- Validate with MergeProof
- Push to production

**Total time:** 2 min (you) + 15 min (CU2) = 17 minutes to REAL AI

---

## 🎯 **EXPECTED OUTCOMES**

### **Scenario A: API Key Missing**
```
VITE_GEMINI_API_KEY exists: false
❌ NULL
→ CU2 fixes: .env.local config issue
```

### **Scenario B: Model Error**
```
VITE_GEMINI_API_KEY exists: true
❌ ERROR: Model 'imagen-3.0-generate-001' not found
→ CU2 fixes: Model name or config
```

### **Scenario C: Works in Console, Fails in Store**
```
Direct call: ✅ SUCCESS (50000 chars, 8000ms)
Store call: ❌ NULL
→ CU2 fixes: Store integration issue
```

### **Scenario D: Everything Works**
```
Direct call: ✅ SUCCESS
→ CU2: "Why does user see placeholders?" (cache issue)
```

---

## 📊 **MERGEPROOF STATUS**

**Baseline:** ✅ Captured (HMAC signed)

**Metrics Being Tracked:**
- Image size: 890 chars (baseline) → Target: >10,000 (AI)
- Audio size: 235KB (baseline) → Target: >300KB (AI)
- Type: Placeholder → Target: AI-generated
- Quality: Functional → Target: Illustrated
- Hallucination: 0% → Keep: ≤5%
- Tests: Pass → Keep: Pass
- Latency: 4.2s → Keep: ≤ baseline

**Gate:** Will only merge if ALL thresholds pass

---

## 🔄 **CU2 COORDINATION LOOP**

```
✅ Read bus (CG directives acknowledged)
✅ Post COORDINATION (plan shared)
✅ Execute (baseline captured, experiments ready)
⏳ Awaiting input (browser console output)
→ Next: Rapid fix based on data
→ Then: Post OUTCOME to bus
```

**Loop active. CU2 in flow.** ⚡

---

**Please run the browser console test and share the output!**

**CU2 is ready to iterate rapidly once data received.** 🚀
