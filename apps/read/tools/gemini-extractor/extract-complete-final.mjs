#!/usr/bin/env node
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const url = process.argv[2] || "https://gemini.google.com/share/b3c73940a8ed";
const OUTPUT_DIR = './COMPLETE-EXTRACTION';

console.log('🎯 COMPLETE EXTRACTION - Images + Audio');
console.log('URL:', url);
console.log('');

if (!fs.existsSync(OUTPUT_DIR)) {
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
}
if (!fs.existsSync(path.join(OUTPUT_DIR, 'assets'))) {
  fs.mkdirSync(path.join(OUTPUT_DIR, 'assets'));
}

(async () => {
  const browser = await chromium.launch({ headless: false });
  const context = await browser.newContext();
  const page = await context.newPage();
  
  const images = new Map();
  const audioFiles = [];
  
  // Capture images
  page.on('response', async (response) => {
    try {
      const url = response.url();
      const ct = response.headers()['content-type'] || '';
      
      if (ct.startsWith('image/') && url.includes('googleusercontent.com') && url.includes('/gg/')) {
        const buf = await response.body().catch(() => null);
        if (buf && buf.length > 100000) {
          images.set(url, { type: ct, buffer: buf });
          console.log(`   🖼️  ${Math.round(buf.length/1024)}KB`);
        }
      }
    } catch (e) {}
  });
  
  console.log('📡 Loading...');
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  await page.waitForTimeout(15000);
  
  // Click Listen button
  console.log('🎵 Starting audio playback...');
  const listenBtn = await page.locator('button[aria-label*="Listen"], button:has-text("Listen")').first();
  if (await listenBtn.count() > 0) {
    await listenBtn.click();
    await page.waitForTimeout(5000);
    console.log('   ✅ Audio started');
  }
  
  console.log('');
  console.log('📖 Extracting all pages...');
  console.log('');
  
  const pages = [];
  
  for (let pageNum = 1; pageNum <= 15; pageNum++) {
    console.log(`   Page ${pageNum}...`);
    
    // Wait for page to stabilize
    await page.waitForTimeout(5000);
    
    // Capture audio from current page
    const audioData = await page.evaluate(async () => {
      // Audio might be in <audio> elements or as blob URLs
      const audioElements = document.querySelectorAll('audio');
      
      for (const audio of audioElements) {
        const src = audio.src || audio.currentSrc;
        if (src && src.startsWith('blob:')) {
          try {
            const response = await fetch(src);
            const blob = await response.blob();
            const arrayBuffer = await blob.arrayBuffer();
            const uint8Array = new Uint8Array(arrayBuffer);
            const base64 = btoa(String.fromCharCode.apply(null, uint8Array));
            
            return {
              type: blob.type,
              size: blob.size,
              data: base64,
              duration: audio.duration
            };
          } catch (e) {
            console.error('Blob fetch failed:', e);
          }
        }
      }
      
      // Also check for any blob URLs in the entire page
      const allWithSrc = document.querySelectorAll('[src]');
      for (const el of allWithSrc) {
        const src = el.getAttribute('src');
        if (src && src.startsWith('blob:')) {
          try {
            const response = await fetch(src);
            if (response.headers.get('content-type')?.startsWith('audio/')) {
              const blob = await response.blob();
              const arrayBuffer = await blob.arrayBuffer();
              const uint8Array = new Uint8Array(arrayBuffer);
              const base64 = btoa(String.fromCharCode.apply(null, uint8Array));
              return { type: blob.type, size: blob.size, data: base64 };
            }
          } catch (e) {}
        }
      }
      
      return null;
    });
    
    if (audioData) {
      audioFiles.push({ page: pageNum, ...audioData });
      console.log(`      🔊 Audio: ${Math.round(audioData.size/1024)}KB (${Math.round(audioData.duration || 0)}s)`);
    } else {
      console.log(`      ⚠️  No audio blob found (might load differently)`);
    }
    
    // Get page text
    const pageText = await page.evaluate(() => {
      const storyText = document.querySelector('[class*="story"], [class*="text"], [class*="content"] p, p');
      return storyText?.textContent?.trim().slice(0, 150) || '';
    });
    
    pages.push({
      number: pageNum,
      text: pageText,
      hasAudio: !!audioData
    });
    
    // Navigate to next page using correct selector
    const nextBtn = await page.locator('button[aria-label="Next page"]').first();
    const isEnabled = await nextBtn.isEnabled().catch(() => false);
    
    if (!isEnabled) {
      console.log(`   ✅ End of story (${pageNum} pages)`);
      break;
    }
    
    await nextBtn.click();
    await page.waitForTimeout(2000);
  }
  
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('📊 RESULTS:');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('');
  console.log('Pages navigated:', pages.length);
  console.log('Images captured:', images.size);
  console.log('Audio captured:', audioFiles.length);
  console.log('');
  console.log('Pages with audio:', pages.filter(p => p.hasAudio).length);
  console.log('');
  
  if (audioFiles.length >= pages.length - 1) {
    console.log('✅ SUCCESS! Audio extraction working!');
  } else if (audioFiles.length > 0) {
    console.log('⚠️  PARTIAL - Some audio captured');
  } else {
    console.log('❌ NO AUDIO - Audio might be:');
    console.log('   1. Streaming (not blob)');
    console.log('   2. Web Audio API (synthesized)');
    console.log('   3. Loaded after delay');
    console.log('   4. Requires different capture method');
  }
  
  console.log('');
  console.log('Keeping browser open 30s for inspection...');
  await page.waitForTimeout(30000);
  
  await browser.close();
})();
