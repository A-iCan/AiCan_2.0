#!/usr/bin/env node
import { chromium } from 'playwright';

const url = "https://gemini.google.com/share/b3c73940a8ed";

console.log('🔍 DEBUG: Finding correct navigation controls');
console.log('');

(async () => {
  const browser = await chromium.launch({ headless: false });
  const page = await browser.newPage();
  
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  await page.waitForTimeout(15000);
  
  // Click Listen
  console.log('🎵 Clicking Listen...');
  const listenButton = await page.locator('button:has-text("Listen")').first();
  if (await listenButton.count() > 0) {
    await listenButton.click();
    await page.waitForTimeout(5000);
    console.log('   ✅ Audio should be playing now');
  }
  
  console.log('');
  console.log('🔍 Finding ALL navigation elements...');
  
  const navInfo = await page.evaluate(() => {
    const info = {
      allButtons: [],
      navElements: [],
      audioElements: [],
      currentPage: ''
    };
    
    // Find all buttons
    document.querySelectorAll('button').forEach((btn, idx) => {
      const text = btn.textContent?.trim() || '';
      const ariaLabel = btn.getAttribute('aria-label') || '';
      const className = btn.className;
      const hasSVG = btn.querySelector('svg') ? 'has-svg' : '';
      
      if (text || ariaLabel || hasSVG) {
        info.allButtons.push({
          index: idx,
          text: text.slice(0, 40),
          ariaLabel: ariaLabel,
          className: className.split(' ').filter(c => c.includes('nav') || c.includes('page') || c.includes('next') || c.includes('prev')).join(' '),
          hasSVG: hasSVG
        });
      }
    });
    
    // Look for page indicators
    const pageIndicators = document.querySelectorAll('[class*="page"], [aria-label*="page"]');
    pageIndicators.forEach(el => {
      if (el.textContent && el.textContent.includes('Page') || el.textContent.match(/\d+\s*\/\s*\d+/)) {
        info.currentPage = el.textContent.trim();
      }
    });
    
    // Find audio elements
    document.querySelectorAll('audio').forEach((audio, idx) => {
      info.audioElements.push({
        index: idx,
        src: audio.src?.slice(0, 60) || 'no src',
        currentSrc: audio.currentSrc?.slice(0, 60) || 'no currentSrc',
        duration: audio.duration,
        paused: audio.paused
      });
    });
    
    return info;
  });
  
  console.log('📊 Navigation Analysis:');
  console.log('  Current page indicator:', navInfo.currentPage || 'not found');
  console.log('  Total buttons:', navInfo.allButtons.length);
  console.log('  Audio elements:', navInfo.audioElements.length);
  console.log('');
  
  if (navInfo.audioElements.length > 0) {
    console.log('🔊 Audio Elements Found:');
    navInfo.audioElements.forEach((audio, i) => {
      console.log(`  ${i+1}. Src: ${audio.src}`);
      console.log(`     Duration: ${audio.duration}s, Paused: ${audio.paused}`);
    });
    console.log('');
  }
  
  console.log('🧭 Potential Navigation Buttons:');
  const navButtons = navInfo.allButtons.filter(b => 
    b.text.toLowerCase().includes('next') || 
    b.text.toLowerCase().includes('prev') ||
    b.ariaLabel.toLowerCase().includes('next') ||
    b.ariaLabel.toLowerCase().includes('prev') ||
    b.ariaLabel.toLowerCase().includes('page') ||
    b.text === '>' ||
    b.text === '<' ||
    (b.hasSVG && b.text === '')
  );
  
  navButtons.forEach((btn, i) => {
    console.log(`  ${i+1}. "${btn.text || '(icon)' }" [${btn.ariaLabel}] - index ${btn.index}`);
  });
  
  console.log('');
  console.log('🧪 Testing navigation (clicking arrow buttons)...');
  console.log('');
  
  // Try clicking the > button (from screenshot shows: < Cover >)
  try {
    const rightArrow = await page.locator('button').filter({ hasText: '>' }).first();
    if (await rightArrow.count() > 0) {
      console.log('   Found > button, clicking...');
      await rightArrow.click();
      await page.waitForTimeout(3000);
      
      const newPage = await page.evaluate(() => {
        const pageEl = document.querySelector('[class*="page"]');
        return pageEl?.textContent || 'unknown';
      });
      console.log('   After click, page:', newPage);
    }
  } catch (e) {
    console.log('   Failed:', e.message);
  }
  
  console.log('');
  console.log('Browser staying open for 60s for you to test navigation...');
  console.log('Try clicking arrows and tell me what works!');
  await page.waitForTimeout(60000);
  
  await browser.close();
})();
