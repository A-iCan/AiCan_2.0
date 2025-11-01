#!/usr/bin/env node
/**
 * SYSTEMATIC TEST SUITE
 * Tests multiple Gemini URLs and records results
 * Goal: n≥30 for statistical validation
 */

import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

// Test URLs (add more as you provide them)
const TEST_URLS = [
  {
    id: 'test-001',
    url: 'https://gemini.google.com/share/b3c73940a8ed',
    status: 'known-success',
    notes: 'Pipkin et Bao story'
  },
  {
    id: 'test-002',
    url: 'https://gemini.google.com/gem/storybook/ee1ee8389f2760b3',
    status: 'known-partial',
    notes: 'Previous extraction failed'
  },
  {
    id: 'test-003',
    url: 'https://gemini.google.com/share/9e5d8366c7f8',
    status: 'new',
    notes: 'User provided URL'
  }
  // Add more URLs here as user provides them
];

const RESULTS_FILE = './test-results.jsonl';
const TEST_DIR = './test-outputs';

// Ensure directories exist
if (!fs.existsSync(TEST_DIR)) {
  fs.mkdirSync(TEST_DIR, { recursive: true });
}

console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log('🧪 SYSTEMATIC TESTING SUITE');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
console.log(`URLs to test: ${TEST_URLS.length}`);
console.log(`Target: n≥30 for statistical validation\n`);

async function testSingleURL(testCase) {
  const startTime = Date.now();
  const outputDir = path.join(TEST_DIR, testCase.id);
  
  console.log(`\n━━━ Test ${testCase.id} ━━━`);
  console.log(`URL: ${testCase.url}`);
  console.log(`Expected: ${testCase.status}`);
  
  const result = {
    id: testCase.id,
    url: testCase.url,
    timestamp: new Date().toISOString(),
    startTime,
    success: false,
    images: 0,
    audio: 0,
    text: 0,
    duration: 0,
    error: null,
    notes: testCase.notes
  };

  let browser, page;
  
  try {
    // Create output directory
    if (!fs.existsSync(outputDir)) {
      fs.mkdirSync(outputDir, { recursive: true });
      fs.mkdirSync(path.join(outputDir, 'assets'), { recursive: true });
    }

    // Launch browser
    browser = await chromium.launch({ 
      headless: true,
      timeout: 60000 
    });
    
    page = await browser.newPage();
    
    const images = [];
    const audio = [];
    const texts = [];
    let audioIndex = 0;
    
    // Capture network responses
    page.on('response', async (response) => {
      try {
        const responseUrl = response.url();
        const ct = response.headers()['content-type'] || '';
        
        // Images
        if (ct.startsWith('image/') && responseUrl.includes('googleusercontent')) {
          const buf = await response.body().catch(() => null);
          if (buf && buf.length > 100000) {
            images.push({ buffer: buf });
          }
        }
        
        // Audio
        if (ct.startsWith('audio/')) {
          const buf = await response.body().catch(() => null);
          if (buf) {
            audioIndex++;
            audio.push({ index: audioIndex, buffer: buf, type: ct });
          }
        }
      } catch (e) {
        // Ignore errors
      }
    });
    
    // Navigate
    console.log('  📡 Loading page...');
    await page.goto(testCase.url, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForTimeout(10000);
    
    // Click Listen
    console.log('  🎵 Starting playback...');
    try {
      await page.click('button:has-text("Listen")', { timeout: 5000 });
      await page.waitForTimeout(3000);
    } catch (e) {
      console.log('  ⚠️  No Listen button');
    }
    
    // Navigate and extract text
    console.log('  📖 Extracting pages...');
    
    for (let i = 1; i <= 13; i++) {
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
        }
      } catch (e) {
        // Continue
      }
      
      // Wait for content
      await page.waitForTimeout(5000);
      
      // Next page
      if (i < 13) {
        try {
          await page.click('button[aria-label="Next page"]', { timeout: 3000 });
          await page.waitForTimeout(2000);
        } catch (e) {
          // Continue
        }
      }
    }
    
    // Save assets
    console.log('  💾 Saving files...');
    
    images.forEach((img, idx) => {
      const filename = `image_${String(idx + 1).padStart(2, '0')}.png`;
      fs.writeFileSync(path.join(outputDir, 'assets', filename), img.buffer);
    });
    
    audio.forEach((aud) => {
      const ext = aud.type.split('/')[1] || 'ogg';
      const filename = `audio_${String(aud.index).padStart(2, '0')}.${ext}`;
      fs.writeFileSync(path.join(outputDir, 'assets', filename), aud.buffer);
    });
    
    // Save manifest
    const manifest = {
      testId: testCase.id,
      url: testCase.url,
      extractedAt: new Date().toISOString(),
      pages: texts,
      stats: {
        images: images.length,
        audio: audio.length,
        textExtracted: texts.length
      }
    };
    
    fs.writeFileSync(path.join(outputDir, 'manifest.json'), JSON.stringify(manifest, null, 2));
    
    // Mark as success
    result.success = true;
    result.images = images.length;
    result.audio = audio.length;
    result.text = texts.length;
    result.duration = Date.now() - startTime;
    
    console.log(`  ✅ SUCCESS`);
    console.log(`     Images: ${images.length}`);
    console.log(`     Audio: ${audio.length}`);
    console.log(`     Text: ${texts.length}`);
    console.log(`     Duration: ${Math.round(result.duration / 1000)}s`);
    
  } catch (error) {
    result.error = error.message;
    result.duration = Date.now() - startTime;
    console.log(`  ❌ FAILED: ${error.message}`);
  } finally {
    if (browser) await browser.close();
  }
  
  // Save result
  fs.appendFileSync(RESULTS_FILE, JSON.stringify(result) + '\n');
  
  return result;
}

async function runTestSuite() {
  console.log('Starting test suite...\n');
  
  const results = [];
  
  for (let i = 0; i < TEST_URLS.length; i++) {
    const result = await testSingleURL(TEST_URLS[i]);
    results.push(result);
    
    // Wait between tests
    if (i < TEST_URLS.length - 1) {
      console.log('\n⏳ Waiting 5s before next test...');
      await new Promise(resolve => setTimeout(resolve, 5000));
    }
  }
  
  // Generate summary
  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('📊 TEST SUMMARY');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  
  const successful = results.filter(r => r.success).length;
  const failed = results.filter(r => !r.success).length;
  const successRate = ((successful / results.length) * 100).toFixed(1);
  
  console.log(`Total tests: ${results.length}`);
  console.log(`Successful: ${successful} (${successRate}%)`);
  console.log(`Failed: ${failed}`);
  
  const avgDuration = results.reduce((sum, r) => sum + r.duration, 0) / results.length;
  console.log(`Avg duration: ${Math.round(avgDuration / 1000)}s`);
  
  if (successful > 0) {
    const successfulResults = results.filter(r => r.success);
    const avgImages = successfulResults.reduce((sum, r) => sum + r.images, 0) / successful;
    const avgAudio = successfulResults.reduce((sum, r) => sum + r.audio, 0) / successful;
    const avgText = successfulResults.reduce((sum, r) => sum + r.text, 0) / successful;
    
    console.log(`\nAverage extraction (successful only):`);
    console.log(`  Images: ${avgImages.toFixed(1)}`);
    console.log(`  Audio: ${avgAudio.toFixed(1)}`);
    console.log(`  Text: ${avgText.toFixed(1)}`);
  }
  
  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log(`📄 Results saved to: ${RESULTS_FILE}`);
  console.log(`📁 Test outputs in: ${TEST_DIR}/`);
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  
  // Statistical validation note
  if (results.length < 30) {
    console.log('⚠️  STATISTICAL NOTE:');
    console.log(`   Current n=${results.length}, need n≥30 for valid statistics`);
    console.log(`   Need ${30 - results.length} more tests\n`);
  } else {
    console.log('✅ STATISTICAL VALIDATION:');
    console.log(`   Sample size n=${results.length} is sufficient`);
    console.log(`   Success rate: ${successRate}% ± confidence interval\n`);
  }
}

// Run the suite
runTestSuite().catch(console.error);

