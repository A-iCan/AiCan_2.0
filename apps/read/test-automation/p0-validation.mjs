#!/usr/bin/env node
/**
 * P0 E2E Validation Script
 * Tests offline asset enrichment without browser
 * Validates: API endpoints, data flow, asset generation
 */

import http from 'http';

const PORT = 3003;
const BASE_URL = `http://localhost:${PORT}`;

// Color output helpers
const colors = {
  reset: '\x1b[0m',
  green: '\x1b[32m',
  red: '\x1b[31m',
  yellow: '\x1b[33m',
  blue: '\x1b[34m',
  cyan: '\x1b[36m'
};

function log(msg, color = 'reset') {
  console.log(`${colors[color]}${msg}${colors.reset}`);
}

function pass(msg) { log(`✅ PASS: ${msg}`, 'green'); }
function fail(msg) { log(`❌ FAIL: ${msg}`, 'red'); }
function info(msg) { log(`ℹ️  ${msg}`, 'cyan'); }
function warn(msg) { log(`⚠️  ${msg}`, 'yellow'); }

// HTTP helper
function httpRequest(url, options = {}) {
  return new Promise((resolve, reject) => {
    const req = http.request(url, options, (res) => {
      let body = '';
      res.on('data', chunk => body += chunk);
      res.on('end', () => {
        resolve({
          statusCode: res.statusCode,
          headers: res.headers,
          body
        });
      });
    });
    req.on('error', reject);
    if (options.body) {
      req.write(options.body);
    }
    req.end();
  });
}

// Test 1: Server Health
async function testServerHealth() {
  log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'blue');
  log('TEST 1: Server Health Check', 'blue');
  log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'blue');
  
  try {
    const start = Date.now();
    const res = await httpRequest(BASE_URL);
    const duration = Date.now() - start;
    
    if (res.statusCode === 200) {
      pass(`Server responding on port ${PORT} (${duration}ms)`);
      return true;
    } else {
      fail(`Server returned status ${res.statusCode}`);
      return false;
    }
  } catch (error) {
    fail(`Server not reachable: ${error.message}`);
    info(`Expected: http://localhost:${PORT}`);
    return false;
  }
}

// Test 2: Generate Story API
async function testGenerateStory() {
  log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'blue');
  log('TEST 2: Generate Story API', 'blue');
  log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'blue');
  
  const payload = JSON.stringify({
    prompt: 'A brave little astronaut discovers a candy planet',
    storyLength: 3, // Shorter for faster test
    voice: 'Kore'
  });
  
  try {
    const start = Date.now();
    const res = await httpRequest(`${BASE_URL}/api/generateStory`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(payload)
      },
      body: payload
    });
    const duration = Date.now() - start;
    
    if (res.statusCode === 200) {
      pass(`Story generation succeeded (${duration}ms)`);
      
      try {
        const data = JSON.parse(res.body);
        info(`Title: "${data.title}"`);
        info(`Pages: ${data.pages?.length || 0}`);
        
        // Check structure
        if (data.title && Array.isArray(data.pages)) {
          pass('Response structure valid');
          return data;
        } else {
          fail('Invalid response structure');
          return null;
        }
      } catch (parseError) {
        fail(`Response not valid JSON: ${res.body.slice(0, 200)}`);
        return null;
      }
    } else {
      fail(`API returned status ${res.statusCode}`);
      info(`Response: ${res.body.slice(0, 200)}`);
      return null;
    }
  } catch (error) {
    fail(`Story generation failed: ${error.message}`);
    return null;
  }
}

// Test 3: Enhance Assets API
async function testEnhanceAssets() {
  log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'blue');
  log('TEST 3: Enhance Assets API (P0 Core)', 'blue');
  log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'blue');
  
  const testSlides = [
    { id: 'slide-1', title: 'Test Slide 1', caption: 'A brave astronaut' },
    { id: 'slide-2', title: 'Test Slide 2', caption: 'Discovers candy' },
    { id: 'slide-3', title: 'Test Slide 3', caption: 'On a sweet planet' }
  ];
  
  const payload = JSON.stringify({ slides: testSlides });
  
  try {
    const start = Date.now();
    const res = await httpRequest(`${BASE_URL}/api/enhanceAssets`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(payload)
      },
      body: payload
    });
    const duration = Date.now() - start;
    
    if (res.statusCode === 200) {
      pass(`Asset enrichment succeeded (${duration}ms)`);
      
      try {
        const data = JSON.parse(res.body);
        const slides = data.slides || [];
        
        info(`Enriched slides: ${slides.length}`);
        
        // Validate each slide
        let allValid = true;
        let withImage = 0;
        let withAudio = 0;
        let imageSizes = [];
        let audioSizes = [];
        
        slides.forEach((slide, i) => {
          const hasImage = !!slide.image;
          const hasAudio = !!slide.audio;
          const imageIsDataUri = hasImage && slide.image.startsWith('data:image/svg+xml;base64,');
          const audioIsDataUri = hasAudio && slide.audio.startsWith('data:audio/wav;base64,');
          
          if (hasImage) withImage++;
          if (hasAudio) withAudio++;
          
          if (hasImage) imageSizes.push(slide.image.length);
          if (hasAudio) audioSizes.push(slide.audio.length);
          
          if (!hasImage || !hasAudio) {
            fail(`Slide ${i + 1}: Missing ${!hasImage ? 'image' : 'audio'}`);
            allValid = false;
          } else if (!imageIsDataUri || !audioIsDataUri) {
            fail(`Slide ${i + 1}: Invalid data URI format`);
            allValid = false;
          } else {
            pass(`Slide ${i + 1}: ✓ image + audio (SVG: ${Math.round(slide.image.length/1024)}KB, WAV: ${Math.round(slide.audio.length/1024)}KB)`);
          }
        });
        
        // Summary
        log('\n📊 ENRICHMENT SUMMARY:', 'cyan');
        info(`Images: ${withImage}/${slides.length} (${Math.round(withImage/slides.length*100)}%)`);
        info(`Audio: ${withAudio}/${slides.length} (${Math.round(withAudio/slides.length*100)}%)`);
        
        if (imageSizes.length > 0) {
          const avgImageSize = imageSizes.reduce((a, b) => a + b, 0) / imageSizes.length;
          info(`Avg image size: ${Math.round(avgImageSize/1024)}KB`);
        }
        
        if (audioSizes.length > 0) {
          const avgAudioSize = audioSizes.reduce((a, b) => a + b, 0) / audioSizes.length;
          info(`Avg audio size: ${Math.round(avgAudioSize/1024)}KB`);
        }
        
        // P0 Success Criteria: 100% asset coverage
        if (withImage === slides.length && withAudio === slides.length) {
          pass('🎉 100% ASSET COVERAGE - P0 CRITERIA MET');
          return true;
        } else {
          fail(`Asset coverage insufficient: ${Math.min(withImage, withAudio)}/${slides.length}`);
          return false;
        }
      } catch (parseError) {
        fail(`Response not valid JSON: ${parseError.message}`);
        return false;
      }
    } else {
      fail(`API returned status ${res.statusCode}`);
      info(`Response: ${res.body.slice(0, 200)}`);
      return false;
    }
  } catch (error) {
    fail(`Asset enrichment failed: ${error.message}`);
    return false;
  }
}

// Test 4: End-to-End Flow
async function testE2EFlow() {
  log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'blue');
  log('TEST 4: End-to-End Flow Simulation', 'blue');
  log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'blue');
  
  info('Simulating: Generate Story → Enrich Assets → Validate Output');
  
  // Step 1: Generate story
  info('\nStep 1: Generating story text...');
  const story = await testGenerateStory();
  if (!story) {
    fail('E2E flow failed at story generation');
    return false;
  }
  
  // Step 2: Transform to manifest format
  info('\nStep 2: Transforming to manifest format...');
  const slides = (story.pages || []).map((p, i) => ({
    id: `slide-${i + 1}`,
    title: `Page ${i + 1}`,
    caption: p.text || '',
    image: p.imageUrl || undefined,
    audio: p.audioData || undefined,
    durationSec: 0
  }));
  
  pass(`Transformed ${slides.length} pages to slides`);
  
  // Step 3: Enrich with assets
  info('\nStep 3: Enriching with offline assets...');
  const payload = JSON.stringify({ slides });
  
  try {
    const res = await httpRequest(`${BASE_URL}/api/enhanceAssets`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(payload)
      },
      body: payload
    });
    
    if (res.statusCode === 200) {
      const data = JSON.parse(res.body);
      const enrichedSlides = data.slides || [];
      
      // Validate enriched output
      const withImage = enrichedSlides.filter(s => s.image).length;
      const withAudio = enrichedSlides.filter(s => s.audio).length;
      
      pass(`Enrichment complete: ${enrichedSlides.length} slides`);
      info(`Images: ${withImage}/${enrichedSlides.length}`);
      info(`Audio: ${withAudio}/${enrichedSlides.length}`);
      
      if (withImage === enrichedSlides.length && withAudio === enrichedSlides.length) {
        pass('🎉 E2E FLOW SUCCESSFUL - All slides enriched');
        return true;
      } else {
        fail('E2E flow incomplete - missing assets');
        return false;
      }
    } else {
      fail(`Enrichment failed with status ${res.statusCode}`);
      return false;
    }
  } catch (error) {
    fail(`E2E flow failed: ${error.message}`);
    return false;
  }
}

// Main test runner
async function runTests() {
  log('\n╔══════════════════════════════════════════════════════════╗', 'cyan');
  log('║         P0 E2E VALIDATION - OFFLINE ASSETS               ║', 'cyan');
  log('╚══════════════════════════════════════════════════════════╝', 'cyan');
  
  const results = {
    serverHealth: false,
    generateStory: false,
    enhanceAssets: false,
    e2eFlow: false
  };
  
  // Run tests
  results.serverHealth = await testServerHealth();
  
  if (results.serverHealth) {
    // Only proceed if server is up
    results.enhanceAssets = await testEnhanceAssets();
    results.e2eFlow = await testE2EFlow();
  } else {
    warn('Skipping API tests - server not available');
  }
  
  // Final summary
  log('\n╔══════════════════════════════════════════════════════════╗', 'cyan');
  log('║                    TEST SUMMARY                          ║', 'cyan');
  log('╚══════════════════════════════════════════════════════════╝', 'cyan');
  
  const tests = [
    { name: 'Server Health', passed: results.serverHealth },
    { name: 'Enhance Assets API', passed: results.enhanceAssets },
    { name: 'E2E Flow', passed: results.e2eFlow }
  ];
  
  tests.forEach(test => {
    const status = test.passed ? '✅ PASS' : '❌ FAIL';
    const color = test.passed ? 'green' : 'red';
    log(`${status} - ${test.name}`, color);
  });
  
  const passedCount = tests.filter(t => t.passed).length;
  const totalCount = tests.length;
  const percentage = Math.round((passedCount / totalCount) * 100);
  
  log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'cyan');
  log(`RESULT: ${passedCount}/${totalCount} tests passed (${percentage}%)`, 
    percentage === 100 ? 'green' : 'yellow');
  
  if (percentage === 100) {
    log('\n🎉 ✅ P0 FIX VALIDATED - ALL TESTS PASSED', 'green');
    log('Offline asset enrichment is working correctly.', 'green');
    log('Ready for browser validation.', 'green');
  } else {
    log('\n⚠️  PARTIAL SUCCESS - Some tests failed', 'yellow');
    log('Review failed tests above for details.', 'yellow');
  }
  
  log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n', 'cyan');
  
  return percentage === 100;
}

// Execute
runTests()
  .then(success => {
    process.exit(success ? 0 : 1);
  })
  .catch(error => {
    fail(`Test runner failed: ${error.message}`);
    console.error(error);
    process.exit(1);
  });

