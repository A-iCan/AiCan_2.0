#!/usr/bin/env node
/**
 * BSX Manual Card Input Test v2
 * Enhanced with better element detection
 */

import { chromium } from '@playwright/test';
import { writeFileSync } from 'fs';
import { join } from 'path';

const APP_URL = 'https://binh-xap-sam.vercel.app/';
const SCREENSHOT_DIR = '/tmp/bsx-test';

async function testManualInput() {
  const browser = await chromium.launch({ headless: false });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 720 },
  });
  const page = await context.newPage();

  const consoleLogs = [];
  const errors = [];

  page.on('console', msg => {
    const logEntry = {
      type: msg.type(),
      text: msg.text(),
      timestamp: new Date().toISOString(),
    };
    consoleLogs.push(logEntry);
    console.log(`[CONSOLE ${logEntry.type}] ${logEntry.text}`);
  });

  page.on('pageerror', error => {
    const errorEntry = {
      message: error.message,
      stack: error.stack,
      timestamp: new Date().toISOString(),
    };
    errors.push(errorEntry);
    console.error(`[PAGE ERROR] ${errorEntry.message}`);
  });

  page.on('requestfailed', request => {
    const failureEntry = {
      url: request.url(),
      failure: request.failure()?.errorText,
      timestamp: new Date().toISOString(),
    };
    errors.push(failureEntry);
    console.error(`[REQUEST FAILED] ${failureEntry.url}: ${failureEntry.failure}`);
  });

  try {
    console.log(`[BSX Test] Navigating to ${APP_URL}...`);
    await page.goto(APP_URL, { waitUntil: 'networkidle', timeout: 30000 });
    await page.waitForTimeout(3000);

    // Get page HTML structure
    const htmlContent = await page.content();
    writeFileSync(join(SCREENSHOT_DIR, 'page-source.html'), htmlContent);
    console.log('[BSX Test] Page source saved');

    // Take screenshot
    await page.screenshot({ path: join(SCREENSHOT_DIR, '01-page-loaded.png'), fullPage: true });

    // Try to find all inputs and buttons
    const allInputs = await page.$$eval('input, textarea, button', elements => 
      elements.map(el => ({
        tag: el.tagName,
        type: el.type || '',
        placeholder: el.placeholder || '',
        id: el.id || '',
        className: el.className || '',
        text: el.textContent?.trim().substring(0, 50) || '',
      }))
    );
    console.log(`[BSX Test] Found ${allInputs.length} inputs/buttons:`);
    allInputs.forEach((el, i) => console.log(`  ${i+1}. ${el.tag} ${el.type} ${el.placeholder} ${el.id} ${el.text}`));

    // Try to find manual input by text content
    const manualInput = await page.$('input[placeholder*="card" i], input[placeholder*="Card" i], textarea[placeholder*="card" i]');
    if (manualInput) {
      console.log('[BSX Test] Found manual input field');
      await manualInput.fill('As Kd Qh Js 10c 9s 8h 7d 6c 5s 4h 3d 2c');
      await page.waitForTimeout(1000);
      await page.screenshot({ path: join(SCREENSHOT_DIR, '02-after-input.png'), fullPage: true });

      // Find and click analyze button
      const analyzeBtn = await page.$('button:has-text("Analyze"), button:has-text("Submit"), button[type="submit"]');
      if (analyzeBtn) {
        console.log('[BSX Test] Clicking analyze button...');
        await analyzeBtn.click();
        await page.waitForTimeout(5000);
        await page.screenshot({ path: join(SCREENSHOT_DIR, '03-after-click.png'), fullPage: true });
      }
    } else {
      console.log('[BSX Test] Manual input not found, trying alternative selectors...');
      // Try clicking on any button that might trigger manual input
      const buttons = await page.$$('button');
      for (const btn of buttons) {
        const text = await btn.textContent();
        if (text && (text.includes('Manual') || text.includes('Input') || text.includes('Card'))) {
          console.log(`[BSX Test] Clicking button: ${text}`);
          await btn.click();
          await page.waitForTimeout(2000);
          break;
        }
      }
      await page.screenshot({ path: join(SCREENSHOT_DIR, '02-after-button-click.png'), fullPage: true });
    }

    await page.waitForTimeout(2000);
    await page.screenshot({ path: join(SCREENSHOT_DIR, '04-final.png'), fullPage: true });

  } catch (error) {
    console.error(`[BSX Test] Error: ${error.message}`);
    errors.push({
      message: error.message,
      stack: error.stack,
      timestamp: new Date().toISOString(),
    });
  } finally {
    await browser.close();
  }

  const results = {
    timestamp: new Date().toISOString(),
    url: APP_URL,
    consoleLogs,
    errors,
  };

  writeFileSync(join(SCREENSHOT_DIR, 'test-results-v2.json'), JSON.stringify(results, null, 2));
  return results;
}

testManualInput().catch(console.error);
