#!/usr/bin/env node
import { chromium } from 'playwright';

const url = "https://gemini.google.com/share/b3c73940a8ed";

console.log('🔍 INSPECTING GEMINI STORYBOOK UI');
console.log('URL:', url);
console.log('');
console.log('Opening browser for manual inspection...');
console.log('Browser will stay open for 2 minutes');
console.log('');

(async () => {
  const browser = await chromium.launch({ headless: false });
  const page = await browser.newPage();
  
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  await page.waitForTimeout(15000);
  
  // Take screenshot
  await page.screenshot({ path: 'storybook-ui.png', fullPage: false });
  console.log('📸 Screenshot saved: storybook-ui.png');
  
  // Detailed UI analysis
  const uiInfo = await page.evaluate(() => {
    return {
      title: document.title,
      allButtons: Array.from(document.querySelectorAll('button')).map(b => ({
        text: b.textContent?.trim().slice(0, 30) || '',
        ariaLabel: b.getAttribute('aria-label') || '',
        className: b.className
      })).filter(b => b.text || b.ariaLabel),
      
      allIcons: document.querySelectorAll('svg, mat-icon, .icon').length,
      allImages: document.querySelectorAll('img').length,
      
      hasStorybook: !!document.querySelector('[class*="storybook"], [class*="story-book"]'),
      hasTTS: !!document.querySelector('[class*="tts"], [aria-label*="audio"], [aria-label*="play"]'),
      
      componentsFound: {
        pageNavigation: !!document.querySelector('[aria-label*="next"], [aria-label*="previous"]'),
        playControls: !!document.querySelector('[aria-label*="play"], [aria-label*="pause"]'),
        volumeControls: !!document.querySelector('[aria-label*="volume"], [aria-label*="sound"]'),
      },
      
      bodyText: document.body.textContent?.slice(0, 500)
    };
  });
  
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('📊 UI INSPECTION RESULTS:');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  
  console.log('Page Title:', uiInfo.title);
  console.log('');
  console.log('Elements:');
  console.log('  Buttons:', uiInfo.allButtons.length);
  console.log('  Icons:', uiInfo.allIcons);
  console.log('  Images:', uiInfo.allImages);
  console.log('');
  console.log('Components Detected:');
  console.log('  Storybook UI:', uiInfo.hasStorybook ? '✅' : '❌');
  console.log('  TTS Controls:', uiInfo.hasTTS ? '✅' : '❌');
  console.log('  Page Navigation:', uiInfo.componentsFound.pageNavigation ? '✅' : '❌');
  console.log('  Play Controls:', uiInfo.componentsFound.playControls ? '✅' : '❌');
  console.log('  Volume Controls:', uiInfo.componentsFound.volumeControls ? '✅' : '❌');
  console.log('');
  
  if (uiInfo.allButtons.length > 0) {
    console.log('📋 Buttons Found:');
    uiInfo.allButtons.slice(0, 15).forEach((btn, i) => {
      console.log(`  ${i+1}. ${btn.ariaLabel || btn.text || '(no label)'}`);
    });
  }
  
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('');
  console.log('🖥️  BROWSER IS OPEN - PLEASE CHECK:');
  console.log('');
  console.log('1. Do you see a "Play" button or speaker icon?');
  console.log('2. Can you click it and hear audio?');
  console.log('3. Are there page numbers or navigation arrows?');
  console.log('');
  console.log('I\'ll wait 2 minutes for you to explore...');
  console.log('Then tell me what you see!');
  console.log('');
  
  await page.waitForTimeout(120000);
  
  await browser.close();
})();
