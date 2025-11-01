#!/usr/bin/env node
import { chromium } from 'playwright';
import fs from 'fs';

const url = "https://gemini.google.com/share/b3c73940a8ed";

console.log('🎯 INTERACTIVE GEMINI STORYBOOK EXTRACTION');
console.log('URL:', url);
console.log('');

(async () => {
  const browser = await chromium.launch({ headless: false }); // Visible browser
  const context = await browser.newContext();
  const page = await context.newPage();
  
  const capturedAssets = [];
  
  page.on('response', async (response) => {
    try {
      const url = response.url();
      const ct = response.headers()['content-type'] || '';
      
      // Look for images and audio
      if (ct.startsWith('image/') || ct.startsWith('audio/') || 
          url.match(/\.(png|jpg|jpeg|gif|webp|svg|mp3|wav|ogg|m4a)(\?|$)/i)) {
        const buf = await response.body().catch(() => null);
        if (buf) {
          capturedAssets.push({
            url: url,
            type: ct,
            size: buf.length,
            data: buf.toString('base64').slice(0, 100) + '...'
          });
          console.log(`   📦 ${ct.startsWith('image/') ? '🖼️ ' : '🔊'} ${Math.round(buf.length/1024)}KB - ${url.slice(0, 60)}...`);
        }
      }
    } catch (e) {
      // Ignore
    }
  });
  
  console.log('📡 Loading page...');
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  
  console.log('⏳ Waiting for storybook to render (15 seconds)...');
  await page.waitForTimeout(15000);
  
  // Try to find and click through story pages
  console.log('🔍 Looking for navigation buttons...');
  
  // Check what's actually on the page
  const pageInfo = await page.evaluate(() => {
    return {
      title: document.title,
      hasImages: document.querySelectorAll('img').length,
      hasAudio: document.querySelectorAll('audio').length,
      hasVideo: document.querySelectorAll('video').length,
      hasCanvas: document.querySelectorAll('canvas').length,
      buttons: Array.from(document.querySelectorAll('button')).map(b => b.textContent?.trim()).filter(t => t),
      imagesSrc: Array.from(document.querySelectorAll('img')).slice(0, 5).map(img => ({
        src: img.src.slice(0, 100),
        isDataUri: img.src.startsWith('data:'),
        isBlob: img.src.startsWith('blob:'),
        isHttp: img.src.startsWith('http')
      }))
    };
  });
  
  console.log('');
  console.log('📊 PAGE ANALYSIS:');
  console.log('  Title:', pageInfo.title);
  console.log('  <img> tags:', pageInfo.hasImages);
  console.log('  <audio> tags:', pageInfo.hasAudio);
  console.log('  <video> tags:', pageInfo.hasVideo);
  console.log('  <canvas> elements:', pageInfo.hasCanvas);
  console.log('');
  
  if (pageInfo.imagesSrc.length > 0) {
    console.log('🖼️  IMAGE SOURCES FOUND:');
    pageInfo.imagesSrc.forEach((img, i) => {
      console.log(`  ${i+1}. ${img.isDataUri ? 'DATA URI' : img.isBlob ? 'BLOB' : img.isHttp ? 'HTTP' : 'OTHER'} - ${img.src}`);
    });
    console.log('');
  }
  
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('📦 TOTAL NETWORK ASSETS CAPTURED:', capturedAssets.length);
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  
  // Save asset summary
  fs.writeFileSync('asset-capture-summary.json', JSON.stringify({
    pageInfo,
    capturedAssets,
    totalCaptured: capturedAssets.length
  }, null, 2));
  
  console.log('Browser will stay open for 30 seconds for you to inspect...');
  await page.waitForTimeout(30000);
  
  await browser.close();
  
  console.log('\n🎯 ANALYSIS COMPLETE');
  console.log('See: asset-capture-summary.json');
  
})();
