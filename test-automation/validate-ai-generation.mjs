#!/usr/bin/env node
/**
 * CU2 - AiDSM exp-028 Validation
 * Tests AI generation directly - zero manual steps
 */

import http from 'http';

const BASE_URL = 'http://localhost:3003';

async function httpPost(url, data) {
  return new Promise((resolve, reject) => {
    const postData = JSON.stringify(data);
    const options = {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(postData)
      }
    };
    
    const req = http.request(url, options, (res) => {
      let body = '';
      res.on('data', chunk => body += chunk);
      res.on('end', () => resolve({ statusCode: res.statusCode, body }));
    });
    req.on('error', reject);
    req.write(postData);
    req.end();
  });
}

console.log('🧪 AiDSM exp-028 Validation - AI Generation Test\n');
console.log('Testing: Real AI images + narration vs placeholders\n');

try {
  const start = Date.now();
  
  const res = await httpPost(`${BASE_URL}/api/generateStory`, {
    prompt: 'A brave little bunny discovers magic',
    storyLength: 2,
    voice: 'Kore'
  });
  
  const duration = Date.now() - start;
  
  if (res.statusCode !== 200) {
    console.error('❌ API failed:', res.statusCode);
    console.log(res.body.slice(0, 200));
    process.exit(1);
  }
  
  const data = JSON.parse(res.body);
  
  console.log('✅ Story generated in', duration, 'ms');
  console.log('Title:', data.title);
  console.log('Pages:', data.pages?.length || 0);
  console.log('');
  
  // Check first page
  const p1 = data.pages[0];
  
  console.log('--- FIRST PAGE ANALYSIS ---');
  console.log('Text:', p1.text?.slice(0, 80) + '...');
  console.log('');
  
  // Image check
  const hasImage = !!p1.imageUrl;
  const imageIsPlaceholder = p1.imageUrl?.includes('Page 1') && p1.imageUrl?.includes('linearGradient');
  const imageIsAI = p1.imageUrl && !imageIsPlaceholder && p1.imageUrl.length > 10000;
  
  console.log('Image:');
  console.log('  exists:', hasImage ? '✅' : '❌');
  console.log('  type:', imageIsPlaceholder ? '🟦 PLACEHOLDER (gradient)' : imageIsAI ? '🎨 AI GENERATED' : '❓ Unknown');
  console.log('  size:', p1.imageUrl?.length || 0, 'chars');
  console.log('  prefix:', p1.imageUrl?.slice(0, 50));
  console.log('');
  
  // Audio check
  const hasAudio = !!p1.audioData;
  const audioIsPlaceholder = p1.audioData === '...base64_data...';
  const audioIsBeep = p1.audioData?.length > 0 && p1.audioData?.length < 300000; // Beep ~176KB, real narration >300KB
  const audioIsAI = p1.audioData?.length > 300000;
  
  console.log('Audio:');
  console.log('  exists:', hasAudio ? '✅' : '❌');
  console.log('  type:', audioIsPlaceholder ? '🔴 PLACEHOLDER TEXT' : audioIsBeep ? '🔊 BEEP TONE' : audioIsAI ? '🎵 AI NARRATION' : '❓ Unknown');
  console.log('  size:', p1.audioData?.length || 0, 'chars');
  console.log('  prefix:', p1.audioData?.slice(0, 50));
  console.log('');
  
  // Verdict
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('OUTCOME:');
  
  if (imageIsAI && audioIsAI) {
    console.log('✅ SUCCESS: AI generation WORKING!');
    console.log('   - Real illustrated images (not placeholders)');
    console.log('   - Real narration audio (not beeps)');
    console.log('   - Generation time:', duration, 'ms');
    console.log('');
    console.log('VERDICT: KEEP ⭐ (exp-028 validated)');
    process.exit(0);
  } else if (imageIsPlaceholder || audioIsBeep) {
    console.log('⚠️  PARTIAL: Still using placeholders');
    console.log('   Image:', imageIsPlaceholder ? 'Gradient card' : imageIsAI ? 'AI' : 'Unknown');
    console.log('   Audio:', audioIsBeep ? 'Beep tone' : audioIsAI ? 'AI' : 'Unknown');
    console.log('');
    console.log('VERDICT: INTEGRATE (AI not fully wired, but code exists)');
    process.exit(2);
  } else {
    console.log('❌ FAIL: Generation produced invalid data');
    console.log('VERDICT: OMIT (rollback needed)');
    process.exit(1);
  }
  
} catch (error) {
  console.error('❌ Test failed:', error.message);
  process.exit(1);
}

