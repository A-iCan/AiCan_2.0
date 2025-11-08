#!/usr/bin/env node
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const url = "https://gemini.google.com/share/b3c73940a8ed";
const OUTPUT_DIR = './ULTIMATE-EXTRACTION';

console.log('🎯 ULTIMATE AUDIO EXTRACTION');
console.log('Method: Long waits + comprehensive audio search');
console.log('');

if (!fs.existsSync(OUTPUT_DIR)) {
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  fs.mkdirSync(path.join(OUTPUT_DIR, 'assets'), { recursive: true });
}

(async () => {
  const browser = await chromium.launch({ headless: false });
  const page = await browser.newPage();
  
  const images = [];
  const audioFiles = [];
  
  // Capture all network responses
  page.on('response', async (response) => {
    try {
      const url = response.url();
      const ct = response.headers()['content-type'] || '';
      
      if (ct.startsWith('image/') && url.includes('googleusercontent')) {
        const buf = await response.body().catch(() => null);
        if (buf && buf.length > 100000) {
          images.push({ url, buffer: buf, type: ct });
        }
      }
      
      // Check for ANY audio responses
      if (ct.includes('audio') || ct.includes('mpeg') || ct.includes('wav') || ct.includes('ogg')) {
        console.log(`   🔊🔊🔊 AUDIO RESPONSE: ${ct} - ${url.slice(0, 80)}`);
        const buf = await response.body().catch(() => null);
        if (buf) {
          audioFiles.push({ url, buffer: buf, type: ct, page: 'network' });
        }
      }
    } catch (e) {}
  });
  
  console.log('📡 Loading...');
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  await page.waitForTimeout(20000);
  
  console.log('🎵 Clicking Listen...');
  await page.click('button:has-text("Listen")').catch(() => {});
  await page.waitForTimeout(8000); // Longer wait
  
  console.log('');
  console.log('📖 Going through all 12 pages...');
  console.log('');
  
  for (let i = 1; i <= 12; i++) {
    console.log(`Page ${i}/12...`);
    
    // LONG wait for audio to fully load
    await page.waitForTimeout(7000);
    
    // Comprehensive audio search
    const audioOnPage = await page.evaluate(async (pageNum) => {
      const results = [];
      
      // Method 1: Audio elements
      const audioEls = document.querySelectorAll('audio, video');
      console.log(`[PAGE ${pageNum}] Found ${audioEls.length} audio/video elements`);
      
      for (const el of audioEls) {
        const src = el.src || el.currentSrc;
        console.log(`[PAGE ${pageNum}] Element src:`, src?.slice(0, 60));
        
        if (src && src.startsWith('blob:')) {
          try {
            const resp = await fetch(src);
            const blob = await resp.blob();
            const ab = await blob.arrayBuffer();
            const arr = new Uint8Array(ab);
            const b64 = btoa(String.fromCharCode(...arr));
            results.push({ method: 'audio-element', type: blob.type, size: blob.size, data: b64 });
            console.log(`[PAGE ${pageNum}] ✅ Captured from <audio>: ${blob.size} bytes`);
          } catch (e) {
            console.error(`[PAGE ${pageNum}] Failed:`, e.message);
          }
        }
      }
      
      // Method 2: Check window for cached blobs
      if (window.__audioCache || window._audioBlobs || window.audioData) {
        console.log(`[PAGE ${pageNum}] Found window audio cache!`);
      }
      
      // Method 3: Search all blob: references
      const allBlobs = [];
      document.querySelectorAll('*').forEach(el => {
        ['src', 'href', 'data-src', 'data-audio'].forEach(attr => {
          const val = el.getAttribute(attr);
          if (val && val.startsWith('blob:')) {
            allBlobs.push(val);
          }
        });
      });
      
      console.log(`[PAGE ${pageNum}] Total blob URLs in DOM: ${allBlobs.length}`);
      
      for (const blobUrl of allBlobs) {
        try {
          const resp = await fetch(blobUrl);
          const ct = resp.headers.get('content-type') || '';
          if (ct.includes('audio')) {
            const blob = await resp.blob();
            const ab = await blob.arrayBuffer();
            const arr = new Uint8Array(ab);
            const b64 = btoa(String.fromCharCode(...arr));
            results.push({ method: 'blob-scan', type: ct, size: blob.size, data: b64 });
            console.log(`[PAGE ${pageNum}] ✅ Captured from blob scan: ${blob.size} bytes`);
          }
        } catch (e) {}
      }
      
      return results;
    }, i);
    
    if (audioOnPage && audioOnPage.length > 0) {
      audioFiles.push({ page: i, audios: audioOnPage });
      console.log(`   ✅ ${audioOnPage.length} audio(s) captured!`);
    } else {
      console.log(`   ❌ No audio captured`);
    }
    
    // Click next
    if (i < 12) {
      await page.click('button[aria-label="Next page"]').catch(() => {});
      await page.waitForTimeout(2000);
    }
  }
  
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('FINAL TALLY:');
  console.log('  Images:', images.length);
  console.log('  Audio captures:', audioFiles.length);
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  
  // Save results
  if (audioFiles.length > 0) {
    console.log('');
    console.log('💾 SAVING AUDIO FILES...');
    audioFiles.forEach((pageAudio) => {
      pageAudio.audios.forEach((audio, idx) => {
        const ext = audio.type.split('/')[1] || 'bin';
        const filename = `audio_page${String(pageAudio.page).padStart(2, '0')}_${idx}.${ext}`;
        const filepath = path.join(OUTPUT_DIR, 'assets', filename);
        const buffer = Buffer.from(audio.data, 'base64');
        fs.writeFileSync(filepath, buffer);
        console.log(`   ✅ ${filename} (${Math.round(buffer.length/1024)}KB)`);
      });
    });
    console.log('');
    console.log('🎉 AUDIO FILES SAVED!');
  }
  
  await page.waitForTimeout(10000);
  await browser.close();
})();
