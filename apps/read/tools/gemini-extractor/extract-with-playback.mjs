#!/usr/bin/env node
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const url = process.argv[2] || "https://gemini.google.com/share/b3c73940a8ed";
const OUTPUT_DIR = './full-extraction-v3';

console.log('🎯 AUDIO EXTRACTION v3 (Trigger Playback)');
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
  
  // Get CDP session for low-level access
  const context = await browser.newContext();
  const page = await context.newPage();
  const client = await page.context().newCDPSession(page);
  
  // Enable audio capture
  await client.send('Network.enable');
  
  const audioData = [];
  
  // Listen for audio responses
  client.on('Network.responseReceived', async (params) => {
    const response = params.response;
    if (response.mimeType && response.mimeType.startsWith('audio/')) {
      console.log(`   🔊 CDP Audio detected: ${response.mimeType}`);
      
      try {
        const body = await client.send('Network.getResponseBody', { 
          requestId: params.requestId 
        });
        
        if (body.base64Encoded) {
          audioData.push({
            url: response.url,
            type: response.mimeType,
            data: body.body,
            size: Buffer.from(body.body, 'base64').length
          });
          console.log(`      ✅ Captured ${Math.round(Buffer.from(body.body, 'base64').length / 1024)}KB`);
        }
      } catch (e) {
        console.log(`      ❌ Failed to get body:`, e.message);
      }
    }
  });
  
  console.log('📡 Loading page...');
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  await page.waitForTimeout(10000);
  
  console.log('🎵 Looking for TTS/Play controls...');
  
  // Find all interactive elements
  const buttons = await page.evaluate(() => {
    const btns = [];
    document.querySelectorAll('button, [role="button"]').forEach((btn, idx) => {
      const text = btn.textContent?.toLowerCase() || '';
      const ariaLabel = btn.getAttribute('aria-label')?.toLowerCase() || '';
      const hasIcon = btn.querySelector('svg, mat-icon, .icon');
      
      if (text.includes('play') || text.includes('audio') || text.includes('sound') ||
          ariaLabel.includes('play') || ariaLabel.includes('audio') || ariaLabel.includes('tts') ||
          (hasIcon && (text === '' || text.trim().length < 3))) {
        btns.push({
          index: idx,
          text: text.slice(0, 50),
          ariaLabel: ariaLabel,
          hasIcon: !!hasIcon
        });
      }
    });
    return btns;
  });
  
  console.log(`Found ${buttons.length} potential play/audio buttons:`);
  buttons.forEach((btn, i) => {
    console.log(`  ${i+1}. ${btn.ariaLabel || btn.text || '(icon only)'}`);
  });
  console.log('');
  
  if (buttons.length > 0) {
    console.log('🎬 Clicking buttons to trigger audio...');
    
    for (let i = 0; i < Math.min(buttons.length, 5); i++) {
      const btn = buttons[i];
      console.log(`   Clicking: ${btn.ariaLabel || btn.text || 'button ' + (i+1)}`);
      
      try {
        await page.click(`button:nth-of-type(${btn.index + 1})`);
        await page.waitForTimeout(3000); // Wait for audio to load
        console.log(`      Waited for audio... (${audioData.length} captured so far)`);
      } catch (e) {
        console.log(`      Failed:`, e.message);
      }
    }
  }
  
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log(`📦 CAPTURED ${audioData.length} AUDIO FILES`);
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  
  if (audioData.length > 0) {
    audioData.forEach((audio, idx) => {
      const ext = audio.type.split('/')[1] || 'bin';
      const filename = `audio_${String(idx + 1).padStart(2, '0')}.${ext}`;
      const filepath = path.join(OUTPUT_DIR, 'assets', filename);
      
      const buffer = Buffer.from(audio.data, 'base64');
      fs.writeFileSync(filepath, buffer);
      console.log(`   ✅ ${filename} (${Math.round(buffer.length/1024)}KB)`);
    });
    
    console.log('');
    console.log('✅ AUDIO EXTRACTION SUCCESSFUL!');
  } else {
    console.log('❌ NO AUDIO CAPTURED via CDP');
    console.log('');
    console.log('This means audio is either:');
    console.log('  1. Generated client-side (Web Audio API)');
    console.log('  2. Requires specific user gestures');
    console.log('  3. Protected from extraction');
    console.log('  4. Loaded via different mechanism');
  }
  
  console.log('');
  console.log('Keeping browser open for manual inspection (30s)...');
  console.log('Try clicking play buttons yourself to see if audio works');
  await page.waitForTimeout(30000);
  
  await browser.close();
})();
