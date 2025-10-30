#!/usr/bin/env node
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const url = "https://gemini.google.com/share/b3c73940a8ed";
const OUTPUT_DIR = './COMPLETE-PACKAGE-FINAL';

console.log('🎯 AUDIO FROM NETWORK RESPONSES');
console.log('Capturing audio/ogg responses directly');
console.log('');

if (!fs.existsSync(OUTPUT_DIR)) {
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  fs.mkdirSync(path.join(OUTPUT_DIR, 'assets'), { recursive: true });
}

(async () => {
  const browser = await chromium.launch({ headless: false });
  const page = await browser.newPage();
  
  const audioResponses = [];
  const images = [];
  let audioIndex = 0;
  
  // Capture audio responses BEFORE they become blobs
  page.on('response', async (response) => {
    try {
      const url = response.url();
      const ct = response.headers()['content-type'] || '';
      
      // Capture images
      if (ct.startsWith('image/') && url.includes('googleusercontent')) {
        const buf = await response.body().catch(() => null);
        if (buf && buf.length > 100000) {
          images.push({ url, buffer: buf, type: ct });
          console.log(`   🖼️  Image ${images.length}: ${Math.round(buf.length/1024)}KB`);
        }
      }
      
      // Capture audio - even if it's a blob URL response
      if (ct === 'audio/ogg' || ct === 'audio/mpeg' || ct === 'audio/wav' || ct.startsWith('audio/')) {
        console.log(`   🔊 Audio detected: ${ct}`);
        
        try {
          const buf = await response.body();
          audioIndex++;
          audioResponses.push({
            index: audioIndex,
            url: url,
            type: ct,
            buffer: buf,
            size: buf.length
          });
          console.log(`      ✅ Captured: ${Math.round(buf.length/1024)}KB`);
        } catch (e) {
          console.log(`      ❌ Failed to get body: ${e.message}`);
        }
      }
    } catch (e) {}
  });
  
  console.log('📡 Loading storybook...');
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  await page.waitForTimeout(15000);
  
  console.log('🎵 Starting playback...');
  await page.click('button:has-text("Listen")').catch(() => {});
  await page.waitForTimeout(5000);
  
  console.log('');
  console.log('📖 Navigating through all pages...');
  
  for (let i = 1; i <= 12; i++) {
    console.log(`Page ${i}/12...`);
    await page.waitForTimeout(6000); // Wait for audio to load
    
    if (i < 12) {
      await page.click('button[aria-label="Next page"]').catch(() => {});
      await page.waitForTimeout(2000);
    }
  }
  
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('💾 SAVING FILES...');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  
  // Save images
  images.forEach((img, idx) => {
    const filename = `image_${String(idx + 1).padStart(2, '0')}.png`;
    const filepath = path.join(OUTPUT_DIR, 'assets', filename);
    fs.writeFileSync(filepath, img.buffer);
    console.log(`   ✅ ${filename} (${Math.round(img.buffer.length/1024)}KB)`);
  });
  
  console.log('');
  
  // Save audio
  audioResponses.forEach((audio) => {
    const ext = audio.type.split('/')[1] || 'ogg';
    const filename = `audio_${String(audio.index).padStart(2, '0')}.${ext}`;
    const filepath = path.join(OUTPUT_DIR, 'assets', filename);
    fs.writeFileSync(filepath, audio.buffer);
    console.log(`   🔊 ${filename} (${Math.round(audio.buffer.length/1024)}KB)`);
  });
  
  // Manifest
  const manifest = {
    title: "L'Aventure de Pipkin et Bao",
    extractedAt: new Date().toISOString(),
    sourceUrl: url,
    stats: {
      images: images.length,
      audio: audioResponses.length,
      pages: 12
    }
  };
  
  fs.writeFileSync(path.join(OUTPUT_DIR, 'manifest.json'), JSON.stringify(manifest, null, 2));
  
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('✅ COMPLETE PACKAGE!');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('');
  console.log('  🖼️  Images:', images.length);
  console.log('  🔊 Audio:', audioResponses.length);
  console.log('  📁 Location:', OUTPUT_DIR);
  console.log('');
  
  if (audioResponses.length >= 10) {
    console.log('🎉🎉🎉 FULL EXTRACTION SUCCESS! 🎉🎉🎉');
  } else if (audioResponses.length > 0) {
    console.log('⚠️  Partial audio capture');
  } else {
    console.log('❌ No audio captured');
  }
  
  await browser.close();
})();
