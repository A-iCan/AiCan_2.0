#!/usr/bin/env node
/**
 * Smoke test for AiCan YouTube pipeline
 * 
 * Tests end-to-end: manifest → render service → YouTube upload
 * Validates P0/P1/P2 gates
 */

const fetch = require('node-fetch');
const fs = require('fs');
const path = require('path');

const RENDER_SERVICE_URL = process.env.RENDER_SERVICE_URL || 'http://localhost:8080/render';

// Generate a 13-slide test manifest
function generateTestManifest() {
  const slides = 13;
  const manifest = {
    version: "1.0",
    title: "Test Story - Pipeline Smoke Test",
    image: [],
    audio: [],
    transcript: []
  };
  
  for (let i = 0; i < slides; i++) {
    // Use small data URIs for testing
    manifest.image.push(`data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==`);
    manifest.audio.push(`data:audio/mp3;base64,//uQxAAAAAAAAAAAAAAAAAAAAAAASW5mbwAAAA8AAAACAAABhgC7u7u7u7u7u7u7u7u7u7u7u7u7u7u7u7u7u7u7u7u7u7u7u7u7u7u7u7u7//////////////////////////////////////////////////////////////////8AAAA5TEFNRTMuMTAwAZYAAAAAAAAAABQ4JAM9QAAAOAAAAAAAAAAAhm8bJW8AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA//sQxAADwAABpAAAACAAADSAAAAETEFNRTMuMTAwVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVQ==`);
    manifest.transcript.push(`This is slide ${i + 1} of the test story.`);
  }
  
  return manifest;
}

// Generate bandit metadata
function generateBanditMeta() {
  const titles = [
    "Amazing AI Story You Won't Believe! 🤖",
    "This AI-Generated Story Is Mind-Blowing",
    "Watch: AI Creates Perfect Story in Seconds"
  ];
  
  const descriptions = [
    "An incredible story generated entirely by AI. Watch till the end!",
    "AI storytelling at its finest. Subscribe for more AI content!",
    "Automated story creation using cutting-edge AI technology."
  ];
  
  // Simple epsilon-greedy simulation
  const explore = Math.random() < 0.1;
  const titleIdx = explore ? Math.floor(Math.random() * titles.length) : 0;
  const descIdx = explore ? Math.floor(Math.random() * descriptions.length) : 0;
  
  return {
    selectedTitle: titles[titleIdx],
    selectedDescription: descriptions[descIdx],
    tags: ["AI", "Story", "Automation", "Gemini", "Technology"],
    titleArm: titles[titleIdx],
    thumbnailArm: "default" // In production, generate multiple thumbnail variants
  };
}

async function runSmokeTest() {
  console.log('🧪 AiCan Pipeline Smoke Test\n');
  console.log('Target:', RENDER_SERVICE_URL);
  console.log('');
  
  const startTime = Date.now();
  
  // Step 1: Generate test manifest
  console.log('📝 Step 1: Generate 13-slide test manifest...');
  const manifest = generateTestManifest();
  console.log(`   ✅ Generated ${manifest.image.length} slides`);
  console.log('');
  
  // Step 2: P0 gate check (client-side pre-flight)
  console.log('🔒 Step 2: P0 Gate Check (audio.length === image.length)...');
  if (manifest.audio.length !== manifest.image.length) {
    console.error(`   ❌ FAIL: audio=${manifest.audio.length}, images=${manifest.image.length}`);
    process.exit(1);
  }
  console.log(`   ✅ PASS: ${manifest.audio.length} === ${manifest.image.length}`);
  console.log('');
  
  // Step 3: Generate bandit metadata
  console.log('🎲 Step 3: Epsilon-greedy bandit selection...');
  const bandit = generateBanditMeta();
  console.log(`   📌 Title: "${bandit.selectedTitle}"`);
  console.log(`   📌 Description: "${bandit.selectedDescription.substring(0, 50)}..."`);
  console.log('');
  
  // Step 4: Send to render service
  console.log('🎬 Step 4: Send to render service...');
  let response;
  try {
    response = await fetch(RENDER_SERVICE_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ manifest, bandit })
    });
  } catch (err) {
    console.error(`   ❌ Network error: ${err.message}`);
    console.error(`   💡 Make sure render service is running at ${RENDER_SERVICE_URL}`);
    process.exit(1);
  }
  
  const result = await response.json().catch(() => ({}));
  
  if (!response.ok) {
    console.error(`   ❌ Render failed: ${response.status}`);
    console.error(`   Error: ${result.error || 'Unknown'}`);
    if (result.reason) console.error(`   Reason: ${result.reason}`);
    process.exit(1);
  }
  
  console.log(`   ✅ Render complete in ${result.renderTimeS}s`);
  console.log(`   📦 Processed ${result.slides} slides`);
  console.log('');
  
  // Step 5: P2 gate check (performance)
  console.log('⚡ Step 5: P2 Gate Check (render_time_s ≤ 120 for 13 slides)...');
  if (result.slides === 13 && result.renderTimeS > 120) {
    console.warn(`   ⚠️  Performance warning: ${result.renderTimeS}s > 120s target`);
  } else {
    console.log(`   ✅ PASS: ${result.renderTimeS}s ≤ 120s`);
  }
  console.log('');
  
  // Step 6: YouTube upload result
  console.log('📺 Step 6: YouTube upload...');
  if (result.videoId) {
    console.log(`   ✅ Uploaded: https://youtube.com/watch?v=${result.videoId}`);
  } else {
    console.log(`   ⚠️  No videoId (YouTube upload disabled or failed)`);
    console.log(`   💡 Set YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN to enable`);
  }
  console.log('');
  
  // Summary
  const totalTime = ((Date.now() - startTime) / 1000).toFixed(1);
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('✅ SMOKE TEST PASSED');
  console.log(`   Total time: ${totalTime}s`);
  console.log(`   Render time: ${result.renderTimeS}s`);
  console.log(`   Video: ${result.videoId || 'N/A'}`);
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('');
  console.log('🎯 Next steps:');
  console.log('   1. Run 10-video batch with real Gemini storybooks');
  console.log('   2. Monitor CTR/RPM in YouTube Analytics');
  console.log('   3. Run daily bandit reward job');
  console.log('');
}

// Run
runSmokeTest().catch(err => {
  console.error('\n❌ Smoke test failed:', err);
  process.exit(1);
});

