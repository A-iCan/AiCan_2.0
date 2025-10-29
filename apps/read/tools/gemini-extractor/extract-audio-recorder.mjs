#!/usr/bin/env node
import { chromium } from 'playwright';
import fs from 'fs';
import path from 'path';

const url = "https://gemini.google.com/share/b3c73940a8ed";
const OUTPUT_DIR = './AUDIO-RECORDING';

console.log('🎯 AUDIO RECORDING METHOD');
console.log('Strategy: Record browser tab audio directly');
console.log('');

if (!fs.existsSync(OUTPUT_DIR)) {
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
}

(async () => {
  const browser = await chromium.launch({ 
    headless: false,
    args: ['--autoplay-policy=no-user-gesture-required']
  });
  const page = await browser.newPage();
  
  console.log('📡 Loading storybook...');
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  await page.waitForTimeout(15000);
  
  console.log('🎵 Starting audio...');
  const listenBtn = await page.locator('button:has-text("Listen")').first();
  if (await listenBtn.count() > 0) {
    await listenBtn.click();
    await page.waitForTimeout(3000);
  }
  
  console.log('🔊 BROWSER IS OPEN - Manual Test Needed:');
  console.log('');
  console.log('PLEASE DO THIS:');
  console.log('1. Click "Listen" if not already playing');
  console.log('2. Use QuickTime/OBS to record system audio');
  console.log('3. Navigate through pages manually');
  console.log('4. Stop recording when done');
  console.log('');
  console.log('OR tell me if you want me to try a different approach!');
  console.log('');
  console.log('Keeping browser open for 3 minutes...');
  
  await page.waitForTimeout(180000);
  
  await browser.close();
})();
