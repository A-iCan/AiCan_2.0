#!/usr/bin/env node
/**
 * BSX Manual Card Input Test
 * Uses Playwright to test manual card input feature
 * SOP v25.0 Compliant
 */

import { chromium } from '@playwright/test';
import { writeFileSync } from 'fs';
import { join } from 'path';

const APP_URL = 'https://binh-xap-sam.vercel.app/';
const SCREENSHOT_DIR = '/tmp/bsx-test';

async function testManualInput() {
  console.log('[BSX Test] Starting Chromium browser...');
  const browser = await chromium.launch({ headless: false });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 720 },
  });
  const page = await context.newPage();

  const consoleLogs = [];
  const errors = [];

  // Capture console logs
  page.on('console', msg => {
    const logEntry = {
      type: msg.type(),
      text: msg.text(),
      timestamp: new Date().toISOString(),
    };
    consoleLogs.push(logEntry);
    console.log(`[CONSOLE ${logEntry.type}] ${logEntry.text}`);
  });

  // Capture page errors
  page.on('pageerror', error => {
    const errorEntry = {
      message: error.message,
      stack: error.stack,
      timestamp: new Date().toISOString(),
    };
    errors.push(errorEntry);
    console.error(`[PAGE ERROR] ${errorEntry.message}`);
  });

  // Capture failed requests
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

    // Wait for page to load
    await page.waitForTimeout(2000);

    // Take initial screenshot
    await page.screenshot({ path: join(SCREENSHOT_DIR, '01-initial-load.png'), fullPage: true });
    console.log('[BSX Test] Initial screenshot captured');

    // Look for manual input field
    const inputSelectors = [
      'input[type="text"]',
      'textarea',
      'input[placeholder*="card"]',
      'input[placeholder*="Card"]',
      '[data-testid*="input"]',
      '[data-testid*="manual"]',
    ];

    let inputElement = null;
    for (const selector of inputSelectors) {
      try {
        inputElement = await page.$(selector);
        if (inputElement) {
          console.log(`[BSX Test] Found input with selector: ${selector}`);
          break;
        }
      } catch (e) {
        // Continue searching
      }
    }

    if (!inputElement) {
      // Try to find any input or textarea
      inputElement = await page.$('input, textarea');
    }

    if (inputElement) {
      console.log('[BSX Test] Input field found, entering test cards...');
      
      // Enter test cards
      const testInput = 'As Kd Qh Js 10c 9s 8h 7d 6c 5s 4h 3d 2c';
      await inputElement.fill(testInput);
      await page.waitForTimeout(500);

      // Take screenshot after input
      await page.screenshot({ path: join(SCREENSHOT_DIR, '02-after-input.png'), fullPage: true });
      console.log('[BSX Test] Screenshot after input captured');

      // Look for submit/analyze button
      const buttonSelectors = [
        'button[type="submit"]',
        'button:has-text("Analyze")',
        'button:has-text("Submit")',
        'button:has-text("Go")',
        '[data-testid*="submit"]',
        '[data-testid*="analyze"]',
      ];

      let button = null;
      for (const selector of buttonSelectors) {
        try {
          button = await page.$(selector);
          if (button) {
            console.log(`[BSX Test] Found button with selector: ${selector}`);
            break;
          }
        } catch (e) {
          // Continue searching
        }
      }

      if (button) {
        console.log('[BSX Test] Clicking analyze button...');
        await button.click();
        await page.waitForTimeout(3000); // Wait for API call

        // Take screenshot after click
        await page.screenshot({ path: join(SCREENSHOT_DIR, '03-after-click.png'), fullPage: true });
        console.log('[BSX Test] Screenshot after click captured');
      } else {
        console.warn('[BSX Test] No submit button found');
      }
    } else {
      console.error('[BSX Test] No input field found');
    }

    // Wait a bit more to capture any delayed errors
    await page.waitForTimeout(2000);

    // Final screenshot
    await page.screenshot({ path: join(SCREENSHOT_DIR, '04-final.png'), fullPage: true });
    console.log('[BSX Test] Final screenshot captured');

  } catch (error) {
    console.error(`[BSX Test] Error during test: ${error.message}`);
    errors.push({
      message: error.message,
      stack: error.stack,
      timestamp: new Date().toISOString(),
    });
  } finally {
    await browser.close();
  }

  // Save results
  const results = {
    timestamp: new Date().toISOString(),
    url: APP_URL,
    consoleLogs,
    errors,
    screenshotCount: 4,
  };

  writeFileSync(join(SCREENSHOT_DIR, 'test-results.json'), JSON.stringify(results, null, 2));
  console.log(`[BSX Test] Results saved to ${SCREENSHOT_DIR}/test-results.json`);
  console.log(`[BSX Test] Console logs: ${consoleLogs.length}`);
  console.log(`[BSX Test] Errors: ${errors.length}`);

  return results;
}

// Run test
testManualInput().catch(console.error);
