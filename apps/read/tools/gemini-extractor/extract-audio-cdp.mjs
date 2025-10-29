#!/usr/bin/env node
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const url = process.argv[2] || "https://gemini.google.com/share/b3c73940a8ed";
const OUTPUT_DIR = './full-extraction-v2';

console.log('🎯 AUDIO EXTRACTION v2 (Using Page Context)');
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
  const page = await browser.newPage();
  
  console.log('📡 Loading page...');
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  
  console.log('⏳ Waiting for storybook to fully load (20s)...');
  await page.waitForTimeout(20000);
  
  console.log('🔍 Analyzing page for audio...');
  
  // Check what audio mechanism is used
  const audioInfo = await page.evaluate(() => {
    const info = {
      audioElements: document.querySelectorAll('audio').length,
      blobUrls: [],
      audioSources: [],
      pageState: {}
    };
    
    // Find all blob URLs in the page
    document.querySelectorAll('*').forEach(el => {
      ['src', 'href', 'data-src'].forEach(attr => {
        const val = el.getAttribute(attr);
        if (val && val.startsWith('blob:')) {
          info.blobUrls.push({
            tag: el.tagName,
            attr: attr,
            url: val
          });
        }
      });
    });
    
    // Check for audio elements
    document.querySelectorAll('audio, video').forEach((el, idx) => {
      info.audioSources.push({
        tag: el.tagName,
        src: el.src,
        currentSrc: el.currentSrc,
        index: idx
      });
    });
    
    // Look for Angular/React state with audio data
    const scripts = document.querySelectorAll('script');
    scripts.forEach(script => {
      const text = script.textContent || '';
      if (text.includes('audio') || text.includes('blob') || text.includes('mp3') || text.includes('wav')) {
        if (text.length < 10000) { // Only small scripts
          info.pageState.foundAudioReferences = true;
        }
      }
    });
    
    return info;
  });
  
  console.log('📊 Page Analysis:');
  console.log('  Audio elements:', audioInfo.audioElements);
  console.log('  Blob URLs found:', audioInfo.blobUrls.length);
  console.log('  Audio sources:', audioInfo.audioSources.length);
  console.log('');
  
  if (audioInfo.blobUrls.length > 0) {
    console.log('🔗 Blob URLs detected:');
    audioInfo.blobUrls.slice(0, 5).forEach((b, i) => {
      console.log(`  ${i+1}. <${b.tag}> ${b.attr}: ${b.url.slice(0, 60)}...`);
    });
    console.log('');
  }
  
  // Try to extract audio by playing each page
  console.log('🎵 Attempting to extract audio via playback...');
  console.log('');
  
  const audioFiles = await page.evaluate(async () => {
    const results = [];
    
    // Method 1: Find all audio elements and fetch their blobs
    const audioElements = document.querySelectorAll('audio');
    console.log('[PAGE] Found', audioElements.length, 'audio elements');
    
    for (let i = 0; i < audioElements.length; i++) {
      const audio = audioElements[i];
      const src = audio.src || audio.currentSrc;
      
      if (src && src.startsWith('blob:')) {
        console.log('[PAGE] Fetching blob:', src.slice(0, 60) + '...');
        try {
          const response = await fetch(src);
          const blob = await response.blob();
          const arrayBuffer = await blob.arrayBuffer();
          const base64 = btoa(String.fromCharCode(...new Uint8Array(arrayBuffer)));
          
          results.push({
            index: i,
            type: blob.type,
            size: blob.size,
            data: base64,
            source: 'audio-element'
          });
          console.log('[PAGE] ✅ Captured audio', i, '-', blob.size, 'bytes');
        } catch (e) {
          console.log('[PAGE] ❌ Failed to fetch blob:', e.message);
        }
      }
    }
    
    // Method 2: Look in window/document for audio data
    const checkGlobalAudio = () => {
      const found = [];
      
      // Common patterns for SPA audio storage
      const checkObj = (obj, path = '') => {
        if (!obj || typeof obj !== 'object' || path.split('.').length > 5) return;
        
        try {
          for (const key in obj) {
            if (key.includes('audio') || key.includes('sound') || key.includes('blob')) {
              const val = obj[key];
              if (typeof val === 'string' && val.startsWith('blob:')) {
                found.push({ path: path + '.' + key, url: val });
              }
            }
          }
        } catch (e) {}
      };
      
      checkObj(window, 'window');
      return found;
    };
    
    const globalAudio = checkGlobalAudio();
    console.log('[PAGE] Global audio references:', globalAudio.length);
    
    return results;
  });
  
  console.log(`✅ Extracted ${audioFiles.length} audio files from page!`);
  
  if (audioFiles.length > 0) {
    console.log('');
    console.log('💾 Saving audio files...');
    audioFiles.forEach((audio, idx) => {
      const ext = audio.type.split('/')[1] || 'bin';
      const filename = `audio_${String(idx + 1).padStart(2, '0')}.${ext}`;
      const filepath = path.join(OUTPUT_DIR, 'assets', filename);
      
      const buffer = Buffer.from(audio.data, 'base64');
      fs.writeFileSync(filepath, buffer);
      console.log(`   ✅ ${filename} (${Math.round(buffer.length/1024)}KB)`);
    });
  }
  
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('🎯 FINAL VERDICT:');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('');
  
  if (audioFiles.length >= 10) {
    console.log('✅ SUCCESS! Audio extraction working!');
  } else {
    console.log('⚠️  AUDIO EXTRACTION CHALLENGING');
    console.log('');
    console.log('Possible reasons:');
    console.log('  1. Audio loads on-demand (need user interaction)');
    console.log('  2. Blobs created dynamically per page');
    console.log('  3. Audio generated via Web Audio API (not blobs)');
    console.log('  4. Requires specific navigation/play patterns');
  }
  
  await browser.close();
})();
