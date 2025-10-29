#!/usr/bin/env node
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const url = process.argv[2] || "https://gemini.google.com/share/b3c73940a8ed";
const OUTPUT_DIR = './full-extraction';

console.log('🎯 FULL EXTRACTION (Images + Audio)');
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
  
  const networkAssets = new Map();
  const blobAudios = [];
  
  // Capture network responses
  page.on('response', async (response) => {
    try {
      const url = response.url();
      const ct = response.headers()['content-type'] || '';
      
      if (ct.startsWith('image/') || ct.startsWith('audio/') || 
          url.match(/\.(png|jpg|jpeg|webp|mp3|wav|ogg)(\?|$)/i)) {
        const buf = await response.body().catch(() => null);
        if (buf && buf.length > 1000) {
          networkAssets.set(url, { type: ct, buffer: buf });
          const icon = ct.startsWith('image/') ? '🖼️ ' : '🔊';
          console.log(`   ${icon} Network: ${Math.round(buf.length/1024)}KB`);
        }
      }
    } catch (e) {}
  });
  
  console.log('📡 Loading page...');
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  
  console.log('⏳ Waiting for initial render...');
  await page.waitForTimeout(10000);
  
  // Inject blob capture script into page
  console.log('💉 Injecting audio capture script...');
  await page.addInitScript(() => {
    window.__capturedAudioBlobs = [];
    
    // Intercept blob URL creation
    const originalCreateObjectURL = URL.createObjectURL;
    URL.createObjectURL = function(blob) {
      const url = originalCreateObjectURL.call(this, blob);
      
      // If it's audio, save it
      if (blob.type.startsWith('audio/')) {
        console.log('[CAPTURE] Audio blob detected:', blob.type, blob.size);
        
        // Read blob data
        const reader = new FileReader();
        reader.onloadend = () => {
          window.__capturedAudioBlobs.push({
            url: url,
            type: blob.type,
            size: blob.size,
            data: reader.result.split(',')[1] // Base64 data
          });
          console.log('[CAPTURE] Audio blob saved to window.__capturedAudioBlobs');
        };
        reader.readAsDataURL(blob);
      }
      
      return url;
    };
  });
  
  // Reload to apply script
  console.log('🔄 Reloading with audio capture...');
  await page.reload({ waitUntil: 'load' });
  await page.waitForTimeout(10000);
  
  console.log('🎵 Triggering audio playback...');
  
  // Try to find and click play button
  try {
    const playButton = await page.locator('button:has-text("Play"), button[aria-label*="play"], button[aria-label*="Play"]').first();
    if (await playButton.count() > 0) {
      console.log('   ▶️  Found play button, clicking...');
      await playButton.click();
      await page.waitForTimeout(3000);
    }
  } catch (e) {
    console.log('   ⚠️  No play button found, trying navigation...');
  }
  
  // Navigate through all pages to trigger audio loading
  console.log('📖 Navigating through pages to load audio...');
  
  try {
    for (let i = 0; i < 15; i++) {
      console.log(`   Page ${i + 1}...`);
      
      // Wait for audio to load
      await page.waitForTimeout(2000);
      
      // Check how many audios captured so far
      const currentCount = await page.evaluate(() => window.__capturedAudioBlobs?.length || 0);
      console.log(`      Audio blobs captured so far: ${currentCount}`);
      
      // Click next
      const nextButton = await page.locator('button:has-text("Next"), button[aria-label*="next"]').first();
      const canClick = await nextButton.count() > 0;
      
      if (!canClick) {
        console.log('   ✅ No more pages');
        break;
      }
      
      await nextButton.click().catch(() => {});
      await page.waitForTimeout(2000);
    }
  } catch (e) {
    console.log('⚠️  Navigation completed or failed:', e.message);
  }
  
  // Extract captured audio blobs
  console.log('');
  console.log('📥 Retrieving captured audio...');
  const capturedAudio = await page.evaluate(() => window.__capturedAudioBlobs || []);
  
  console.log(`✅ Found ${capturedAudio.length} audio blobs!`);
  console.log('');
  
  // Save everything
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('💾 SAVING FILES...');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  
  const savedImages = [];
  const savedAudio = [];
  
  // Save network images
  let imgIdx = 1;
  for (const [url, {type, buffer}] of networkAssets) {
    if (type.startsWith('image/')) {
      const ext = type.split('/')[1]?.split(';')[0] || 'bin';
      const filename = `image_${String(imgIdx).padStart(2, '0')}.${ext}`;
      const filepath = path.join(OUTPUT_DIR, 'assets', filename);
      fs.writeFileSync(filepath, buffer);
      savedImages.push({ filename, size: buffer.length, url });
      console.log(`   ✅ ${filename} (${Math.round(buffer.length/1024)}KB)`);
      imgIdx++;
    }
  }
  
  // Save captured audio blobs
  capturedAudio.forEach((audio, idx) => {
    const ext = audio.type.split('/')[1]?.split(';')[0] || 'mp3';
    const filename = `audio_${String(idx + 1).padStart(2, '0')}.${ext}`;
    const filepath = path.join(OUTPUT_DIR, 'assets', filename);
    
    const buffer = Buffer.from(audio.data, 'base64');
    fs.writeFileSync(filepath, buffer);
    savedAudio.push({ filename, size: audio.size, type: audio.type });
    console.log(`   🔊 ${filename} (${Math.round(audio.size/1024)}KB) - ${audio.type}`);
  });
  
  // Save manifest
  const manifest = {
    title: "Gemini Storybook Extraction",
    extractedAt: new Date().toISOString(),
    sourceUrl: url,
    images: savedImages,
    audio: savedAudio,
    stats: {
      totalImages: savedImages.length,
      totalAudio: savedAudio.length,
      totalSize: savedImages.reduce((sum, a) => sum + a.size, 0) + 
                 savedAudio.reduce((sum, a) => sum + a.size, 0)
    }
  };
  
  fs.writeFileSync(
    path.join(OUTPUT_DIR, 'manifest.json'),
    JSON.stringify(manifest, null, 2)
  );
  
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('✅ EXTRACTION COMPLETE');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  console.log('📁 Output:', OUTPUT_DIR);
  console.log('');
  console.log('📊 Final Results:');
  console.log('  🖼️  Images:', savedImages.length);
  console.log('  🔊 Audio:', savedAudio.length);
  console.log('  💾 Total:', Math.round(manifest.stats.totalSize / 1024 / 1024), 'MB');
  console.log('');
  
  if (savedImages.length > 10 && savedAudio.length > 10) {
    console.log('🎉 SUCCESS! Full package extracted (images + audio)!');
  } else if (savedImages.length > 10) {
    console.log('⚠️  PARTIAL: Images complete, audio incomplete');
    console.log(`   Got ${savedAudio.length} audio files, expected ~${savedImages.length}`);
  } else {
    console.log('❌ INCOMPLETE: Extraction failed');
  }
  
  console.log('');
  console.log('Keeping browser open for 10 seconds for inspection...');
  await page.waitForTimeout(10000);
  
  await browser.close();
  
  console.log('✅ Browser closed');
})();
