#!/usr/bin/env node
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const url = process.argv[2] || "https://gemini.google.com/share/b3c73940a8ed";
const OUTPUT_DIR = './FULL-PACKAGE';

console.log('🎯 FULL PACKAGE EXTRACTION (Images + Audio)');
console.log('URL:', url);
console.log('Strategy: Click Listen, navigate pages, capture audio');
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
  const audioBlobs = [];
  
  // Capture network images
  page.on('response', async (response) => {
    try {
      const url = response.url();
      const ct = response.headers()['content-type'] || '';
      
      if (ct.startsWith('image/') && url.includes('googleusercontent.com')) {
        const buf = await response.body().catch(() => null);
        if (buf && buf.length > 100000) { // Only large story images
          images.set(url, { type: ct, buffer: buf });
          console.log(`   🖼️  Image: ${Math.round(buf.length/1024)}KB`);
        }
      }
    } catch (e) {}
  });
  
  console.log('📡 Loading storybook...');
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  
  console.log('⏳ Waiting for full render (15s)...');
  await page.waitForTimeout(15000);
  
  console.log('🔍 Looking for "Listen" button...');
  
  // Find and click Listen button
  const listenButton = await page.locator('button:has-text("Listen"), button[aria-label*="Listen"]').first();
  const hasListen = await listenButton.count() > 0;
  
  if (hasListen) {
    console.log('   ✅ Found "Listen" button!');
    console.log('   🎵 Clicking to start audio...');
    await listenButton.click();
    await page.waitForTimeout(3000);
    console.log('   ✅ Audio started!');
  } else {
    console.log('   ⚠️  No "Listen" button found, trying play icons...');
    const playButton = await page.locator('button[aria-label*="play"], button[aria-label*="Play"]').first();
    if (await playButton.count() > 0) {
      await playButton.click();
      await page.waitForTimeout(3000);
    }
  }
  
  console.log('');
  console.log('📖 Navigating through pages and capturing audio...');
  console.log('');
  
  const pages = [];
  let pageNum = 0;
  
  // Function to capture current page audio
  const captureCurrentPageAudio = async () => {
    pageNum++;
    console.log(`   Page ${pageNum}...`);
    
    // Wait for audio to load
    await page.waitForTimeout(4000);
    
    // Try to find and download audio blob
    const audioData = await page.evaluate(async () => {
      // Look for audio elements
      const audios = document.querySelectorAll('audio');
      
      for (const audio of audios) {
        if (audio.src && audio.src.startsWith('blob:')) {
          try {
            const response = await fetch(audio.src);
            const blob = await response.blob();
            const arrayBuffer = await blob.arrayBuffer();
            const base64 = btoa(String.fromCharCode(...new Uint8Array(arrayBuffer)));
            
            return {
              type: blob.type,
              size: blob.size,
              data: base64,
              duration: audio.duration || 0
            };
          } catch (e) {
            console.error('[PAGE] Failed to fetch blob:', e);
            return null;
          }
        }
      }
      
      // Also check for blob URLs anywhere in the page
      const allElements = document.querySelectorAll('[src]');
      for (const el of allElements) {
        const src = el.getAttribute('src');
        if (src && src.startsWith('blob:') && src.includes('audio')) {
          try {
            const response = await fetch(src);
            const blob = await response.blob();
            const arrayBuffer = await blob.arrayBuffer();
            const base64 = btoa(String.fromCharCode(...new Uint8Array(arrayBuffer)));
            return { type: blob.type, size: blob.size, data: base64 };
          } catch (e) {}
        }
      }
      
      return null;
    });
    
    if (audioData) {
      audioBlobs.push({ page: pageNum, ...audioData });
      console.log(`      🔊 Audio captured: ${Math.round(audioData.size/1024)}KB (${audioData.type})`);
    } else {
      console.log(`      ⚠️  No audio found on this page`);
    }
    
    // Get page text
    const pageText = await page.evaluate(() => {
      // Look for story text (common class patterns)
      const textEl = document.querySelector('[class*="story-text"], [class*="page-text"], p');
      return textEl?.textContent?.trim() || '';
    });
    
    pages.push({
      number: pageNum,
      text: pageText.slice(0, 200),
      hasAudio: !!audioData
    });
  };
  
  // Capture cover/first page
  await captureCurrentPageAudio();
  
  // Navigate through remaining pages
  for (let i = 0; i < 20; i++) {
    const nextButton = await page.locator('button:has-text("Next"), button[aria-label*="next"], button >> svg').last();
    const canClick = await nextButton.count() > 0 && await nextButton.isEnabled().catch(() => false);
    
    if (!canClick) {
      console.log('');
      console.log(`   ✅ Reached end (${pageNum} pages total)`);
      break;
    }
    
    await nextButton.click();
    await page.waitForTimeout(2000);
    await captureCurrentPageAudio();
  }
  
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('💾 SAVING COMPLETE PACKAGE...');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  
  // Save images
  let imgIdx = 1;
  const savedImages = [];
  for (const [url, {type, buffer}] of images) {
    const ext = type.split('/')[1]?.split(';')[0] || 'png';
    const filename = `image_${String(imgIdx).padStart(2, '0')}.${ext}`;
    const filepath = path.join(OUTPUT_DIR, 'assets', filename);
    fs.writeFileSync(filepath, buffer);
    savedImages.push({ filename, size: buffer.length });
    console.log(`   ✅ ${filename} (${Math.round(buffer.length/1024)}KB)`);
    imgIdx++;
  }
  
  // Save audio
  console.log('');
  const savedAudio = [];
  audioBlobs.forEach((audio, idx) => {
    const ext = audio.type.split('/')[1] || 'mp3';
    const filename = `audio_page_${String(audio.page).padStart(2, '0')}.${ext}`;
    const filepath = path.join(OUTPUT_DIR, 'assets', filename);
    
    const buffer = Buffer.from(audio.data, 'base64');
    fs.writeFileSync(filepath, buffer);
    savedAudio.push({ filename, size: audio.size, page: audio.page });
    console.log(`   🔊 ${filename} (${Math.round(buffer.length/1024)}KB)`);
  });
  
  // Save manifest
  const manifest = {
    title: "L'Aventure de Pipkin et Bao",
    extractedAt: new Date().toISOString(),
    sourceUrl: url,
    pages: pages,
    images: savedImages,
    audio: savedAudio,
    stats: {
      totalPages: pages.length,
      totalImages: savedImages.length,
      totalAudio: savedAudio.length,
      pagesWithAudio: pages.filter(p => p.hasAudio).length
    }
  };
  
  fs.writeFileSync(
    path.join(OUTPUT_DIR, 'manifest.json'),
    JSON.stringify(manifest, null, 2)
  );
  
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('✅ EXTRACTION COMPLETE!');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  console.log('📊 Final Package:');
  console.log('  📖 Pages:', manifest.stats.totalPages);
  console.log('  🖼️  Images:', manifest.stats.totalImages);
  console.log('  🔊 Audio:', manifest.stats.totalAudio);
  console.log('  ✅ Pages with audio:', manifest.stats.pagesWithAudio);
  console.log('');
  console.log('📁 Saved to:', OUTPUT_DIR);
  console.log('');
  
  if (manifest.stats.totalAudio >= manifest.stats.totalPages - 1) {
    console.log('🎉 SUCCESS! FULL PACKAGE EXTRACTED!');
    console.log('   Images + Audio complete!');
  } else if (manifest.stats.totalAudio > 0) {
    console.log('⚠️  PARTIAL SUCCESS');
    console.log(`   Got ${manifest.stats.totalAudio}/${manifest.stats.totalPages} audio files`);
  } else {
    console.log('❌ AUDIO NOT CAPTURED');
    console.log('   Images only');
  }
  
  await browser.close();
  console.log('');
  console.log('✅ Browser closed');
})();
