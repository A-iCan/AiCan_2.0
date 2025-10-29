#!/usr/bin/env node
/**
 * Audio Quality Test
 * 
 * Tests audio generation quality across languages and voices.
 * Measures: generation time, audio size, format compliance.
 * 
 * Usage: node audio-quality-test.mjs
 */

import https from 'https';
import { performance } from 'perf_hooks';
import fs from 'fs';
import path from 'path';

const API_ENDPOINT = 'https://ai-can-read.vercel.app/api/generateStory';

const VOICES = ['Kore', 'Aoede', 'Charon', 'Fenrir', 'Puck'];

const TEST_PROMPTS = {
  en: { text: 'A robot discovers music', voice: 'Kore' },
  es: { text: 'Un pájaro aprende a volar', voice: 'Aoede' },
  ja: { text: '小さな魚の冒険', voice: 'Puck' }
};

const colors = {
  reset: '\x1b[0m',
  green: '\x1b[32m',
  red: '\x1b[31m',
  yellow: '\x1b[33m',
  cyan: '\x1b[36m'
};

function log(emoji, message, color = colors.reset) {
  console.log(`${color}${emoji} ${message}${colors.reset}`);
}

function pass(message) { log('✅', message, colors.green); }
function fail(message) { log('❌', message, colors.red); }
function info(message) { log('ℹ️', message, colors.cyan); }

async function httpRequest(url, options = {}) {
  return new Promise((resolve, reject) => {
    const req = https.request(url, options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => resolve({ 
        statusCode: res.statusCode, 
        headers: res.headers, 
        body: data 
      }));
    });
    req.on('error', reject);
    req.setTimeout(120000, () => {
      req.destroy();
      reject(new Error('Timeout after 120s'));
    });
    if (options.body) {
      req.write(options.body);
    }
    req.end();
  });
}

async function testAudioGeneration(language, prompt, voice) {
  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`);
  console.log(`🎵 Testing ${language.toUpperCase()} - Voice: ${voice}`);
  console.log(`━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n`);

  info(`Prompt: "${prompt}"`);
  
  const payload = {
    prompt,
    language,
    storyLength: 2, // Short for faster testing
    voice,
    includeAudio: true // KEY: Enable audio
  };

  const start = performance.now();

  try {
    info('Generating story with audio...');
    const response = await httpRequest(API_ENDPOINT, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    const duration = Math.round(performance.now() - start);

    if (response.statusCode === 200) {
      const data = JSON.parse(response.body);
      
      // Analyze audio data (check both narrationAudio and audioData fields)
      const pagesWithAudio = data.pages.filter(p => p.narrationAudio || p.audioData);
      const pagesWithoutAudio = data.pages.filter(p => !p.narrationAudio && !p.audioData);
      
      if (pagesWithAudio.length > 0) {
        pass(`Audio generated successfully (${duration}ms)`);
        info(`Title: "${data.title}"`);
        info(`Pages with audio: ${pagesWithAudio.length}/${data.pages.length}`);
        
        // Check audio format
        const firstAudio = pagesWithAudio[0].narrationAudio || pagesWithAudio[0].audioData;
        const audioSize = firstAudio.length;
        const isBase64 = /^[A-Za-z0-9+/=]+$/.test(firstAudio);
        
        info(`Audio format: ${isBase64 ? 'Valid Base64' : 'Invalid'}`);
        info(`Avg audio size: ${Math.round(audioSize / 1024)}KB per page`);
        
        // Estimate audio duration (rough: ~1KB = ~1 second for compressed audio)
        const estimatedDuration = Math.round((audioSize / 1024) / 2);
        info(`Estimated duration: ~${estimatedDuration}s per page`);
        
        return {
          success: true,
          language,
          voice,
          duration,
          title: data.title,
          pagesWithAudio: pagesWithAudio.length,
          totalPages: data.pages.length,
          audioSize,
          isBase64,
          estimatedDuration
        };
      } else {
        fail('No audio generated in response');
        return { 
          success: false, 
          language, 
          voice, 
          duration,
          error: 'No audio in pages' 
        };
      }
    } else {
      fail(`API error: ${response.statusCode}`);
      return { 
        success: false, 
        language, 
        voice,
        statusCode: response.statusCode,
        error: response.body.substring(0, 200)
      };
    }
  } catch (error) {
    const duration = Math.round(performance.now() - start);
    fail(`Audio test failed: ${error.message}`);
    return { 
      success: false, 
      language, 
      voice,
      duration,
      error: error.message 
    };
  }
}

async function main() {
  console.log('\n╔══════════════════════════════════════════════════════════════╗');
  console.log('║                                                              ║');
  console.log('║           🎵 Audio Quality Test Suite 🎵                    ║');
  console.log('║                                                              ║');
  console.log('╚══════════════════════════════════════════════════════════════╝\n');

  const startTime = performance.now();
  const results = [];

  // Test each language
  for (const [lang, config] of Object.entries(TEST_PROMPTS)) {
    const result = await testAudioGeneration(lang, config.text, config.voice);
    results.push(result);
    
    // Small delay between tests
    await new Promise(resolve => setTimeout(resolve, 1000));
  }

  const totalTime = Math.round(performance.now() - startTime);

  // Report
  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('📊 Audio Quality Report');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

  const successful = results.filter(r => r.success);
  const failed = results.filter(r => !r.success);

  console.log(`✅ Successful: ${successful.length}/${results.length}`);
  console.log(`❌ Failed: ${failed.length}/${results.length}`);
  console.log(`⏱️  Total time: ${(totalTime / 1000).toFixed(1)}s`);
  console.log('');

  if (successful.length > 0) {
    console.log('Audio Quality Metrics:');
    successful.forEach(r => {
      console.log(`\n   ${r.language.toUpperCase()} (${r.voice}):`);
      console.log(`   • Generation time: ${r.duration}ms`);
      console.log(`   • Audio coverage: ${r.pagesWithAudio}/${r.totalPages} pages`);
      console.log(`   • Avg size: ${Math.round(r.audioSize / 1024)}KB/page`);
      console.log(`   • Est. duration: ~${r.estimatedDuration}s/page`);
      console.log(`   • Format: ${r.isBase64 ? '✓ Valid' : '✗ Invalid'}`);
    });
  }

  if (failed.length > 0) {
    console.log('\n\nFailed tests:');
    failed.forEach(f => {
      console.log(`   ${colors.red}✗${colors.reset} ${f.language} (${f.voice}): ${f.error}`);
    });
  }

  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

  // Save report
  const outputDir = path.join(process.cwd(), 'generated-stories');
  const report = {
    timestamp: new Date().toISOString(),
    results,
    summary: {
      successful: successful.length,
      failed: failed.length,
      total: results.length,
      totalTimeMs: totalTime
    }
  };

  const reportPath = path.join(outputDir, `audio-test-${Date.now()}.json`);
  fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));
  info(`Report saved: ${reportPath}`);

  console.log('');
  process.exit(failed.length === 0 ? 0 : 1);
}

main().catch(console.error);

