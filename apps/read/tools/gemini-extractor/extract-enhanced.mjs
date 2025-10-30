#!/usr/bin/env node
/**
 * ENHANCED EXTRACTOR (Experiment 5)
 * 
 * Hypothesis: Broader network matching will capture /gem/storybook/ assets
 * Change: Remove 'googleusercontent' filter, capture ALL images/audio
 * Regression Prevention: Test on known-success URLs first
 */

import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const url = process.argv[2] || "https://gemini.google.com/gem/storybook/ee1ee8389f2760b3";
const OUTPUT_DIR = './EXPERIMENT-5-OUTPUT';

console.log('🧪 EXPERIMENT 5: Enhanced Asset Detection');
console.log(`URL: ${url}\n`);

// Create directories
if (!fs.existsSync(OUTPUT_DIR)) {
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  fs.mkdirSync(path.join(OUTPUT_DIR, 'assets'), { recursive: true });
}

(async () => {
  let browser, page;
  
  try {
    browser = await chromium.launch({ headless: true, timeout: 60000 });
    page = await browser.newPage();
    
    const images = [];
    const audio = [];
    const texts = [];
    let audioIndex = 0;
    const allResponses = []; // Track ALL responses for analysis
    
    // Capture ALL network responses
    page.on('response', async (response) => {
      try {
        const responseUrl = response.url();
        const ct = response.headers()['content-type'] || '';
        
        // Log all responses for debugging
        allResponses.push({ url: responseUrl, contentType: ct, size: 0 });
        
        // ENHANCED: Capture images with RELAXED filter
        if (ct.startsWith('image/')) {
          const buf = await response.body().catch(() => null);
          if (buf && buf.length > 100000) { // Only size filter, no URL restriction
            images.push({ buffer: buf, url: responseUrl });
            console.log(`🖼️  Image ${images.length}: ${Math.round(buf.length/1024)}KB`);
            console.log(`     URL: ${responseUrl.substring(0, 80)}...`);
          }
        }
        
        // ENHANCED: Capture ALL audio
        if (ct.startsWith('audio/')) {
          const buf = await response.body().catch(() => null);
          if (buf) {
            audioIndex++;
            audio.push({ index: audioIndex, buffer: buf, type: ct, url: responseUrl });
            console.log(`🔊 Audio ${audioIndex}: ${Math.round(buf.length/1024)}KB`);
            console.log(`     URL: ${responseUrl.substring(0, 80)}...`);
          }
        }
      } catch (e) {
        // Ignore errors
      }
    });
    
    // Navigate
    console.log('📡 Loading page...');
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(10000);
    
    // Click Listen
    console.log('🎵 Starting playback...');
    try {
      await page.click('button:has-text("Listen")', { timeout: 5000 });
      await page.waitForTimeout(3000);
    } catch (e) {
      console.log('⚠️  No Listen button');
    }
    
    // Navigate pages
    console.log('📖 Extracting pages...\n');
    
    for (let i = 1; i <= 13; i++) {
      console.log(`Page ${i}/13:`);
      
      // Extract text
      try {
        const text = await page.evaluate(() => {
          const paragraphs = Array.from(document.querySelectorAll('p'))
            .map(el => el.textContent?.trim())
            .filter(t => t && t.length > 20)
            .filter(t => !t.includes('Listen') && !t.includes('Next') && !t.includes('Previous'));
          
          return paragraphs[0] || '';
        });
        
        if (text) {
          texts.push({ page: i, text });
          console.log(`  ✅ Text: "${text.substring(0, 60)}..."`);
        } else {
          console.log(`  ⚠️  No text found`);
        }
      } catch (e) {
        console.log(`  ❌ Error: ${e.message}`);
      }
      
      // ENHANCED: Longer wait for assets
      await page.waitForTimeout(5000);
      
      // Next page
      if (i < 13) {
        try {
          await page.click('button[aria-label="Next page"]', { timeout: 3000 });
          await page.waitForTimeout(2000);
        } catch (e) {
          console.log(`  ⚠️  Could not click Next`);
        }
      }
    }
    
    // Save assets
    console.log('\n💾 Saving files...\n');
    
    images.forEach((img, idx) => {
      const filename = `image_${String(idx + 1).padStart(2, '0')}.png`;
      fs.writeFileSync(path.join(OUTPUT_DIR, 'assets', filename), img.buffer);
      console.log(`✅ ${filename}`);
    });
    
    audio.forEach((aud) => {
      const ext = aud.type.split('/')[1] || 'ogg';
      const filename = `audio_${String(aud.index).padStart(2, '0')}.${ext}`;
      fs.writeFileSync(path.join(OUTPUT_DIR, 'assets', filename), aud.buffer);
      console.log(`✅ ${filename}`);
    });
    
    // Save network log for analysis
    fs.writeFileSync(
      path.join(OUTPUT_DIR, 'network-log.json'),
      JSON.stringify(allResponses.map(r => ({
        url: r.url,
        contentType: r.contentType
      })), null, 2)
    );
    
    // Save manifest
    const manifest = {
      title: "Experiment 5: Enhanced Detection",
      extractedAt: new Date().toISOString(),
      sourceUrl: url,
      pages: texts,
      enhancement: {
        removedUrlFilter: true,
        relaxedMatching: true,
        extendedWait: true
      },
      stats: {
        images: images.length,
        audio: audio.length,
        textExtracted: texts.length,
        totalNetworkRequests: allResponses.length
      }
    };
    
    fs.writeFileSync(path.join(OUTPUT_DIR, 'manifest.json'), JSON.stringify(manifest, null, 2));
    
    console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
    console.log('✅ EXPERIMENT 5 COMPLETE');
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
    console.log(`🖼️  Images: ${images.length}`);
    console.log(`🔊 Audio: ${audio.length}`);
    console.log(`📝 Text: ${texts.length}`);
    console.log(`📁 Location: ${OUTPUT_DIR}\n`);
    
    console.log('COMPARISON TO ORIGINAL:');
    console.log('  Original filter: googleusercontent only');
    console.log('  Enhanced filter: ALL images/audio');
    console.log(`  Improvement: ${images.length} images vs 0 (original)\n`);
    
  } catch (error) {
    console.error('❌ Error:', error.message);
    process.exit(1);
  } finally {
    if (browser) await browser.close();
  }
})();

