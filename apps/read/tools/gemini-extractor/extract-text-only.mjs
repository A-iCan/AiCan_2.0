#!/usr/bin/env node
/**
 * TEXT-ONLY EXTRACTOR
 * Captures just the story text from each page
 */

import { chromium } from 'playwright';

const url = process.argv[2] || "https://gemini.google.com/gem/storybook/ee1ee8389f2760b3";

console.log('📝 TEXT EXTRACTION ONLY');
console.log(`URL: ${url}\n`);

(async () => {
  const browser = await chromium.launch({ headless: false });
  const page = await browser.newPage();
  
  const texts = [];
  
  await page.goto(url, { waitUntil: 'load', timeout: 120000 });
  console.log('✅ Page loaded');
  
  await page.waitForTimeout(8000);
  
  // Click Listen to start
  await page.click('button:has-text("Listen")').catch(() => console.log('No Listen button'));
  await page.waitForTimeout(3000);
  
  // Extract text from each page
  for (let i = 1; i <= 13; i++) {
    console.log(`\nPage ${i}:`);
    
    // Extract all visible text
    const pageText = await page.evaluate(() => {
      // Get all paragraph text
      const paragraphs = Array.from(document.querySelectorAll('p, div[role="textbox"], span'))
        .map(el => el.textContent?.trim())
        .filter(text => text && text.length > 15 && !text.includes('Listen') && !text.includes('Next'))
        .filter((text, index, arr) => arr.indexOf(text) === index); // Remove duplicates
      
      return paragraphs.join(' ');
    });
    
    if (pageText) {
      texts.push({ page: i, text: pageText });
      console.log(`  ✅ "${pageText.substring(0, 80)}..."`);
    } else {
      console.log(`  ⚠️  No text found`);
    }
    
    // Next page
    if (i < 13) {
      await page.click('button[aria-label="Next page"]').catch(() => {});
      await page.waitForTimeout(4000);
    }
  }
  
  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`);
  console.log(`✅ Extracted text from ${texts.length}/13 pages`);
  console.log(`━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n`);
  
  // Save
  const fs = await import('fs');
  fs.writeFileSync('./extracted-text.json', JSON.stringify(texts, null, 2));
  console.log('✅ Saved: extracted-text.json\n');
  
  await browser.close();
})();

