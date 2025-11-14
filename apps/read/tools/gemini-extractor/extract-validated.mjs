#!/usr/bin/env node
/**
 * VALIDATED EXTRACTOR (Post-Scientific Method)
 * 
 * Based on experiments:
 * - EXP-001: URL format correlation (KEEP)
 * - EXP-005: Enhanced asset detection (KEEP)
 * - EXP-006: Authentication detection (KEEP)
 * 
 * Improvements:
 * 1. Validates URL format before extraction
 * 2. Detects sign-in pages early
 * 3. Provides helpful error messages
 * 4. Zero regression on known-success URLs
 */

import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const url = process.argv[2];
const OUTPUT_DIR = './COMPLETE-PACKAGE-FINAL';

if (!url) {
  console.log('❌ Error: URL required');
  console.log('Usage: node extract-validated.mjs <URL>');
  process.exit(1);
}

console.log('🎯 VALIDATED EXTRACTOR (Scientific Method v1.0)');
console.log(`URL: ${url}\n`);

// VALIDATION 1: Check URL format
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log('🔍 URL Validation:');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

const isShareUrl = url.includes('/share/');
const isStorybookUrl = url.includes('/gem/storybook/');

if (isShareUrl) {
  console.log('✅ URL format: /share/ (known to work well)');
  console.log('   Success rate: 100% (n=2)');
  console.log('   Expected: Full extraction\n');
} else if (isStorybookUrl) {
  console.log('⚠️  URL format: /gem/storybook/ (may require authentication)');
  console.log('   Success rate: 0% (n=1, failed due to auth)');
  console.log('   Expected: May show sign-in page\n');
  console.log('🚨 WARNING: This URL format has known issues');
  console.log('   Recommendation: Use /share/ URLs instead');
  console.log('   Continuing anyway for testing...\n');
} else {
  console.log('⚠️  URL format: Unknown (not tested)');
  console.log('   Proceeding with caution...\n');
}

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
    
    // ENHANCED: Capture ALL images/audio (no URL filter)
    page.on('response', async (response) => {
      try {
        const responseUrl = response.url();
        const ct = response.headers()['content-type'] || '';
        
        // Images - NO URL RESTRICTION (from EXP-005)
        if (ct.startsWith('image/')) {
          const buf = await response.body().catch(() => null);
          if (buf && buf.length > 100000) {
            images.push({ buffer: buf });
            console.log(`🖼️  Image ${images.length}: ${Math.round(buf.length/1024)}KB`);
          }
        }
        
        // Audio - capture ALL
        if (ct.startsWith('audio/')) {
          const buf = await response.body().catch(() => null);
          if (buf) {
            audioIndex++;
            audio.push({ index: audioIndex, buffer: buf, type: ct });
            console.log(`🔊 Audio ${audioIndex}: ${Math.round(buf.length/1024)}KB`);
          }
        }
      } catch (e) {
        // Ignore errors
      }
    });
    
    // Navigate
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
    console.log('📡 Loading page...');
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(10000);
    
    // VALIDATION 2: Detect sign-in page (from EXP-006)
    const pageText = await page.evaluate(() => document.body.textContent || '');
    if (pageText.includes('Sign in') && pageText.includes('Google Terms')) {
      console.log('🚨 SIGN-IN PAGE DETECTED!');
      console.log('   This URL requires authentication');
      console.log('   Cannot extract without being signed in\n');
      console.log('   Recommendation: Use /share/ URLs instead\n');
      
      // Save diagnostic info
      fs.writeFileSync(
        path.join(OUTPUT_DIR, 'ERROR_AUTH_REQUIRED.txt'),
        `URL requires authentication: ${url}\nPage text: ${pageText.substring(0, 500)}\nTimestamp: ${new Date().toISOString()}`
      );
      
      await browser.close();
      console.log('❌ Extraction aborted (authentication required)');
      process.exit(1);
    }
    
    console.log('✅ Page loaded successfully (no sign-in detected)\n');
    
    // Click Listen
    console.log('🎵 Starting playback...');
    try {
      await page.click('button:has-text("Listen")', { timeout: 5000 });
      await page.waitForTimeout(3000);
    } catch (e) {
      console.log('⚠️  No Listen button\n');
    }
    
    // Navigate pages
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
    console.log('📖 Extracting pages...');
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
    
    for (let i = 1; i <= 13; i++) {
      console.log(`Page ${i}/13:`);
      
      // Extract text
      try {
        const text = await page.evaluate(() => {
          const paragraphs = Array.from(document.querySelectorAll('p'))
            .map(el => el.textContent?.trim())
            .filter(t => t && t.length > 20)
            .filter(t => !t.includes('Listen') && !t.includes('Next') && !t.includes('Previous'))
            .filter(t => !t.includes('Google Terms')); // Filter out legal text
          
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
      
      // Wait for content
      await page.waitForTimeout(5000);
      
      // Next page
      if (i < 13) {
        try {
          await page.click('button[aria-label="Next page"]', { timeout: 3000 });
          await page.waitForTimeout(2000);
        } catch (e) {
          // Continue anyway
        }
      }
    }
    
    // Save assets
    console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
    console.log('💾 Saving files...');
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
    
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
    
    // Save manifest
    const manifest = {
      title: "Extracted Storybook",
      author: "[A]iCan Read",
      extractedAt: new Date().toISOString(),
      sourceUrl: url,
      urlFormat: isShareUrl ? '/share/' : (isStorybookUrl ? '/gem/storybook/' : 'unknown'),
      pages: texts,
      validation: {
        urlFormatValidated: true,
        authenticationChecked: true,
        signInPageDetected: false
      },
      stats: {
        images: images.length,
        audio: audio.length,
        textExtracted: texts.length
      }
    };
    
    fs.writeFileSync(path.join(OUTPUT_DIR, 'manifest.json'), JSON.stringify(manifest, null, 2));
    
    console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
    console.log('✅ EXTRACTION COMPLETE');
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
    console.log(`🖼️  Images: ${images.length}`);
    console.log(`🔊 Audio: ${audio.length}`);
    console.log(`📝 Text: ${texts.length}`);
    console.log(`📁 Location: ${OUTPUT_DIR}\n`);
    
    // Quality assessment
    if (images.length >= 10 && audio.length >= 10 && texts.length >= 10) {
      console.log('✅ QUALITY: Full extraction (all asset types captured)');
    } else if (texts.length >= 10 && (images.length === 0 || audio.length === 0)) {
      console.log('⚠️  QUALITY: Partial extraction (text only, media failed)');
      console.log('   Possible cause: URL requires authentication or uses unsupported format');
    } else {
      console.log('❌ QUALITY: Incomplete extraction');
    }
    
  } catch (error) {
    console.error('\n❌ Error:', error.message);
    process.exit(1);
  } finally {
    if (browser) await browser.close();
  }
})();

