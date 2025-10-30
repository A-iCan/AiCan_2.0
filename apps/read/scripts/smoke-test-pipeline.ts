#!/usr/bin/env tsx
/**
 * Smoke test for full AiCan pipeline:
 * Extension capture → Orchestrator → Render Service → YouTube
 * 
 * Usage:
 *   npx tsx scripts/smoke-test-pipeline.ts
 */

import { promises as fs } from 'fs';
import * as path from 'path';

const ORCHESTRATOR_URL = process.env.ORCHESTRATOR_URL || 'https://aican-read-v4.vercel.app/api/pipeline';
const RENDER_SERVICE_URL = process.env.RENDER_SERVICE_URL || 'http://localhost:8080/render';

interface OpenStoryManifest {
  version: string;
  title: string;
  image: string[];
  audio: string[];
  transcript: string[];
}

// Generate a test 13-slide manifest
function generateTestManifest(): OpenStoryManifest {
  const slides = Array.from({ length: 13 }, (_, i) => ({
    image: `data:image/svg+xml;base64,${Buffer.from(`
      <svg width="1920" height="1080" xmlns="http://www.w3.org/2000/svg">
        <rect width="1920" height="1080" fill="#${Math.floor(Math.random()*16777215).toString(16)}"/>
        <text x="960" y="540" font-size="120" fill="white" text-anchor="middle">Slide ${i+1}</text>
      </svg>
    `).toString('base64')}`,
    audio: `data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=`, // 1 sample silence
    transcript: `This is slide ${i+1} of our test story.`
  }));

  return {
    version: "1.0",
    title: "Smoke Test Story",
    image: slides.map(s => s.image),
    audio: slides.map(s => s.audio),
    transcript: slides.map(s => s.transcript)
  };
}

async function runSmokeTest() {
  console.log('🧪 AiCan Pipeline Smoke Test\n');
  console.log('Target:', RENDER_SERVICE_URL);
  console.log('Orchestrator:', ORCHESTRATOR_URL);
  console.log('');

  const startTime = Date.now();
  const manifest = generateTestManifest();

  console.log(`✅ Generated ${manifest.image.length}-slide test manifest`);
  
  // P0 Gate check
  if (manifest.audio.length !== manifest.image.length) {
    console.error('❌ P0 GATE FAILED: audio.length !== image.length');
    process.exit(1);
  }
  console.log('✅ P0 Gate: audio.length === image.length');

  try {
    // Call render service directly (bypass orchestrator for smoke test)
    console.log('\n📡 Sending to render service...');
    const response = await fetch(RENDER_SERVICE_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        manifest,
        bandit: {
          selectedTitle: '[SMOKE TEST] AI Story #' + Date.now(),
          selectedDescription: 'Automated smoke test of AiCan pipeline',
          tags: ['smoke-test', 'ai', 'automated']
        }
      })
    });

    const result = await response.json();
    const totalTime = (Date.now() - startTime) / 1000;

    if (!response.ok) {
      console.error('❌ Render service error:', result);
      process.exit(1);
    }

    console.log('\n✅ RENDER SUCCESS');
    console.log('   Slides:', result.slides);
    console.log('   Render time:', result.renderTimeS?.toFixed(2), 's');
    console.log('   Total time:', totalTime.toFixed(2), 's');
    
    if (result.videoId) {
      console.log('   YouTube:', `https://youtube.com/watch?v=${result.videoId}`);
    } else {
      console.log('   YouTube: skipped (YT_OFF or no credentials)');
    }

    // P2 Gate check
    if (manifest.image.length === 13 && result.renderTimeS > 120) {
      console.warn('⚠️  P2 GATE WARNING: render took', result.renderTimeS, 's (target ≤120s @ 13 slides)');
    } else {
      console.log('✅ P2 Gate: render_time_s ≤ 120 @ 13 slides');
    }

    // Write results to outcome_locks
    const outcome = {
      ts: new Date().toISOString(),
      test: 'smoke-test-pipeline',
      status: 'PASS',
      renderTimeS: result.renderTimeS,
      totalTimeS: totalTime,
      slides: result.slides,
      videoId: result.videoId || null,
      gates: {
        p0: 'PASS',
        p2: result.renderTimeS <= 120 ? 'PASS' : 'WARN'
      }
    };

    await fs.mkdir('/Users/nguythe/DevAge/outcome_locks', { recursive: true });
    await fs.appendFile(
      '/Users/nguythe/DevAge/outcome_locks/smoke_test_results.jsonl',
      JSON.stringify(outcome) + '\n'
    );

    console.log('\n📊 Results logged to outcome_locks/smoke_test_results.jsonl');
    console.log('🎉 SMOKE TEST PASSED\n');

  } catch (err: any) {
    console.error('❌ SMOKE TEST FAILED:', err.message);
    
    const outcome = {
      ts: new Date().toISOString(),
      test: 'smoke-test-pipeline',
      status: 'FAIL',
      error: err.message
    };

    await fs.appendFile(
      '/Users/nguythe/DevAge/outcome_locks/smoke_test_results.jsonl',
      JSON.stringify(outcome) + '\n'
    );
    
    process.exit(1);
  }
}

runSmokeTest();

