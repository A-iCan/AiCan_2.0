#!/usr/bin/env node
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const url = "https://gemini.google.com/share/b3c73940a8ed";
const OUTPUT_DIR = './extracted-storybook/assets';

console.log('🔊 EXTRACTING AUDIO FROM GEMINI STORYBOOK');
console.log('');

(async () => {
  const browser = await chromium.launch({ headless: false });
  const page = await browser.newPage();
  
  const audioData = [];
  
  // Intercept audio requests and blob creations
  await page.route('**/*', async (route) => {
    const req = route.request();
    const response = await route.fetch();
    
    if (req.url().includes('audio') || req.url().includes('tts') || 
        response.headers()['content-type']?.startsWith('audio/')) {
      const buffer = await response.body();
      console.log(`   🔊 Intercepted audio: ${buffer.length} bytes`);
      audioData.push({ url: req.url(), buffer });
    }
    
    route.continue();
  });
  
  console.log('📡 Loading storybook...');
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  await page.waitForTimeout(10000);
  
  console.log('🎵 Extracting audio from page...');
  
  // Extract audio data from page context
  const audioFromPage = await page.evaluate(() => {
    const audios = [];
    
    // Look for audio elements
    document.querySelectorAll('audio').forEach((audio, idx) => {
      if (audio.src) {
        audios.push({ type: 'audio-element', src: audio.src, index: idx });
      }
    });
    
    // Look for blob URLs in the page
    const allElements = document.querySelectorAll('[src], [href]');
    allElements.forEach((el, idx) => {
      const src = el.getAttribute('src') || el.getAttribute('href');
      if (src && src.startsWith('blob:')) {
        audios.push({ type: 'blob-reference', src, tagName: el.tagName });
      }
    });
    
    return audios;
  });
  
  console.log('📊 Audio references found:', audioFromPage.length);
  audioFromPage.forEach((a, i) => {
    console.log(`  ${i+1}. ${a.type} - ${a.src.slice(0, 60)}...`);
  });
  
  // Try to trigger audio playback to capture it
  console.log('');
  console.log('🎯 Attempting to play audio to capture data...');
  
  const capturedAudioBuffers = await page.evaluate(async () => {
    const results = [];
    
    // Find and play each audio element
    const audioElements = document.querySelectorAll('audio');
    for (let i = 0; i < audioElements.length; i++) {
      const audio = audioElements[i];
      try {
        // Try to fetch the blob if it exists
        if (audio.src && audio.src.startsWith('blob:')) {
          const response = await fetch(audio.src);
          const blob = await response.blob();
          const arrayBuffer = await blob.arrayBuffer();
          const base64 = btoa(String.fromCharCode(...new Uint8Array(arrayBuffer)));
          results.push({
            index: i,
            type: blob.type,
            size: blob.size,
            data: base64
          });
        }
      } catch (e) {
        console.error('Failed to fetch audio', i, e);
      }
    }
    
    return results;
  });
  
  console.log('✅ Captured', capturedAudioBuffers.length, 'audio buffers from page');
  
  // Save audio files
  capturedAudioBuffers.forEach((audio, idx) => {
    const ext = audio.type.split('/')[1] || 'bin';
    const filename = `audio_${String(idx + 1).padStart(2, '0')}.${ext}`;
    const buffer = Buffer.from(audio.data, 'base64');
    
    fs.writeFileSync(path.join(OUTPUT_DIR, filename), buffer);
    console.log(`   💾 ${filename} (${Math.round(buffer.length/1024)}KB)`);
  });
  
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('✅ AUDIO EXTRACTION COMPLETE');
  console.log('   Files saved:', capturedAudioBuffers.length);
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  
  await browser.close();
})();
