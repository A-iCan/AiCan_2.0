#!/usr/bin/env node
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const url = "https://gemini.google.com/share/b3c73940a8ed";
const OUTPUT_DIR = './extracted-storybook';

console.log('🎯 FULL GEMINI STORYBOOK EXTRACTION');
console.log('URL:', url);
console.log('Output:', OUTPUT_DIR);
console.log('');

// Create output directory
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
  
  const assets = new Map(); // URL -> {type, buffer}
  let audioCount = 0;
  
  page.on('response', async (response) => {
    try {
      const url = response.url();
      const ct = response.headers()['content-type'] || '';
      
      if (ct.startsWith('image/') || ct.startsWith('audio/') || 
          url.match(/\.(png|jpg|jpeg|webp|mp3|wav|ogg)(\?|$)/i)) {
        const buf = await response.body().catch(() => null);
        if (buf && buf.length > 1000) { // Skip tiny images
          assets.set(url, { type: ct, buffer: buf });
          const icon = ct.startsWith('image/') ? '🖼️ ' : '🔊';
          console.log(`   ${icon} ${Math.round(buf.length/1024)}KB - ${path.basename(url).slice(0, 40)}`);
        }
      }
    } catch (e) {}
  });
  
  console.log('📡 Loading storybook...');
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  
  console.log('⏳ Waiting for initial render (20s)...');
  await page.waitForTimeout(20000);
  
  console.log('🔍 Looking for page navigation...');
  
  // Try to navigate through pages to load all audio
  try {
    const nextButton = await page.locator('button:has-text("Next"), button[aria-label*="next"], button[aria-label*="Next"]').first();
    const hasNext = await nextButton.count() > 0;
    
    if (hasNext) {
      console.log('📖 Found navigation! Cycling through pages...');
      for (let i = 0; i < 15; i++) { // Max 15 pages
        console.log(`   Page ${i + 1}...`);
        await nextButton.click().catch(() => {});
        await page.waitForTimeout(3000); // Wait for audio/images to load
        
        // Check if we can still go next
        const canContinue = await nextButton.isEnabled().catch(() => false);
        if (!canContinue) {
          console.log('   ✅ Reached end of story');
          break;
        }
      }
    } else {
      console.log('⚠️  No navigation found, content may load differently');
    }
  } catch (e) {
    console.log('⚠️  Navigation failed:', e.message);
  }
  
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('💾 SAVING ASSETS...');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  
  const images = [];
  const audios = [];
  
  let imgIdx = 1;
  let audioIdx = 1;
  
  for (const [url, {type, buffer}] of assets) {
    const ext = type.split('/')[1]?.split(';')[0] || 'bin';
    let filename;
    
    if (type.startsWith('image/')) {
      filename = `image_${String(imgIdx).padStart(2, '0')}.${ext}`;
      images.push({ filename, size: buffer.length, url });
      imgIdx++;
    } else if (type.startsWith('audio/')) {
      filename = `audio_${String(audioIdx).padStart(2, '0')}.${ext}`;
      audios.push({ filename, size: buffer.length, url });
      audioIdx++;
    } else {
      continue;
    }
    
    const filepath = path.join(OUTPUT_DIR, 'assets', filename);
    fs.writeFileSync(filepath, buffer);
    console.log(`   ✅ ${filename} (${Math.round(buffer.length/1024)}KB)`);
  }
  
  // Save manifest
  const manifest = {
    title: "L'Aventure de Pipkin et Bao",
    extractedAt: new Date().toISOString(),
    sourceUrl: url,
    images: images,
    audio: audios,
    totalImages: images.length,
    totalAudio: audios.length
  };
  
  fs.writeFileSync(
    path.join(OUTPUT_DIR, 'manifest.json'),
    JSON.stringify(manifest, null, 2)
  );
  
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('✅ EXTRACTION COMPLETE');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  console.log('📁 Output directory:', OUTPUT_DIR);
  console.log('');
  console.log('📊 Summary:');
  console.log('  🖼️  Images:', images.length);
  console.log('  🔊 Audio:', audios.length);
  console.log('  📄 Manifest: manifest.json');
  console.log('');
  console.log('🎯 VERDICT:');
  
  if (images.length >= 10 && audios.length > 0) {
    console.log('✅ SUCCESS! Full storybook content extracted!');
    console.log('   All images and audio captured from Gemini Storybook');
  } else if (images.length > 0) {
    console.log('⚠️  PARTIAL SUCCESS - Images captured, limited audio');
    console.log(`   Images: ${images.length}, Audio: ${audios.length}`);
  } else {
    console.log('❌ FAILED - No story assets captured');
  }
  
  await browser.close();
})();
