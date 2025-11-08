#!/usr/bin/env node
/**
 * BSX Complete Manual Input Test
 * Tests full flow: click manual button -> enter cards -> analyze
 */

import { chromium } from '@playwright/test';
import { writeFileSync } from 'fs';
import { join } from 'path';

const APP_URL = 'https://binh-xap-sam.vercel.app/';
const SCREENSHOT_DIR = '/tmp/bsx-test';

async function testCompleteFlow() {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 720 },
  });
  const page = await context.newPage();

  const consoleLogs = [];
  const errors = [];
  const networkLogs = [];

  page.on('console', msg => {
    const logEntry = {
      type: msg.type(),
      text: msg.text(),
      timestamp: new Date().toISOString(),
    };
    consoleLogs.push(logEntry);
    if (msg.type() === 'error') {
      console.error(`[CONSOLE ERROR] ${logEntry.text}`);
    } else {
      console.log(`[CONSOLE ${logEntry.type}] ${logEntry.text}`);
    }
  });

  page.on('pageerror', error => {
    const errorEntry = {
      message: error.message,
      stack: error.stack,
      timestamp: new Date().toISOString(),
    };
    errors.push(errorEntry);
    console.error(`[PAGE ERROR] ${errorEntry.message}`);
    if (errorEntry.stack) {
      console.error(errorEntry.stack);
    }
  });

  page.on('requestfailed', request => {
    const failureEntry = {
      url: request.url(),
      failure: request.failure()?.errorText,
      method: request.method(),
      timestamp: new Date().toISOString(),
    };
    errors.push(failureEntry);
    console.error(`[REQUEST FAILED] ${failureEntry.method} ${failureEntry.url}: ${failureEntry.failure}`);
  });

  page.on('response', response => {
    if (!response.ok() && response.status() >= 400) {
      networkLogs.push({
        url: response.url(),
        status: response.status(),
        statusText: response.statusText(),
        timestamp: new Date().toISOString(),
      });
    }
  });

  try {
    console.log(`[BSX Test] Navigating to ${APP_URL}...`);
    await page.goto(APP_URL, { waitUntil: 'networkidle', timeout: 30000 });
    await page.waitForTimeout(2000);
    await page.screenshot({ path: join(SCREENSHOT_DIR, '01-initial.png'), fullPage: true });

    // Click "Add Cards Manually" button
    console.log('[BSX Test] Clicking "+ Add Cards Manually" button...');
    const manualBtn = await page.$('button:has-text("Add Cards Manually")');
    if (manualBtn) {
      await manualBtn.click();
      await page.waitForTimeout(2000);
      await page.screenshot({ path: join(SCREENSHOT_DIR, '02-after-manual-click.png'), fullPage: true });
    } else {
      console.error('[BSX Test] Manual button not found!');
    }

    // Find input field (should appear after clicking manual button)
    console.log('[BSX Test] Looking for input field...');
    await page.waitForTimeout(1000);
    
    const inputSelectors = [
      'input[type="text"]',
      'textarea',
      'input[placeholder*="card" i]',
      'input[placeholder*="Card" i]',
      '[data-testid*="input"]',
      '[data-testid*="manual"]',
    ];

    let inputFound = false;
    for (const selector of inputSelectors) {
      try {
        const input = await page.$(selector);
        if (input) {
          const isVisible = await input.isVisible();
          if (isVisible) {
            console.log(`[BSX Test] Found visible input: ${selector}`);
            const testCards = 'As Kd Qh Js 10c 9s 8h 7d 6c 5s 4h 3d 2c';
            await input.fill(testCards);
            await page.waitForTimeout(1000);
            await page.screenshot({ path: join(SCREENSHOT_DIR, '03-after-input.png'), fullPage: true });
            inputFound = true;
            break;
          }
        }
      } catch (e) {
        // Continue
      }
    }

    if (!inputFound) {
      console.warn('[BSX Test] No input field found, checking page structure...');
      const allInputs = await page.$$('input, textarea');
      console.log(`[BSX Test] Found ${allInputs.length} total input elements`);
      for (let i = 0; i < allInputs.length; i++) {
        const input = allInputs[i];
        const info = await input.evaluate(el => ({
          tag: el.tagName,
          type: el.type,
          placeholder: el.placeholder,
          id: el.id,
          visible: el.offsetParent !== null,
        }));
        console.log(`  Input ${i+1}: ${JSON.stringify(info)}`);
      }
    }

    // Look for analyze/submit button
    console.log('[BSX Test] Looking for analyze button...');
    const analyzeSelectors = [
      'button:has-text("Analyze")',
      'button:has-text("Submit")',
      'button[type="submit"]',
      'button:has-text("Go")',
    ];

    let analyzeBtn = null;
    for (const selector of analyzeSelectors) {
      try {
        analyzeBtn = await page.$(selector);
        if (analyzeBtn && await analyzeBtn.isVisible()) {
          console.log(`[BSX Test] Found analyze button: ${selector}`);
          break;
        }
      } catch (e) {
        // Continue
      }
    }

    if (analyzeBtn) {
      console.log('[BSX Test] Clicking analyze button...');
      await analyzeBtn.click();
      await page.waitForTimeout(5000); // Wait for API call
      await page.screenshot({ path: join(SCREENSHOT_DIR, '04-after-analyze.png'), fullPage: true });
    } else {
      console.warn('[BSX Test] Analyze button not found');
    }

    // Wait for any final errors
    await page.waitForTimeout(2000);
    await page.screenshot({ path: join(SCREENSHOT_DIR, '05-final.png'), fullPage: true });

    // Get page content for analysis
    const pageContent = await page.content();
    writeFileSync(join(SCREENSHOT_DIR, 'page-source.html'), pageContent);

  } catch (error) {
    console.error(`[BSX Test] Error: ${error.message}`);
    errors.push({
      message: error.message,
      stack: error.stack,
      timestamp: new Date().toISOString(),
    });
    await page.screenshot({ path: join(SCREENSHOT_DIR, 'error-screenshot.png'), fullPage: true });
  } finally {
    await browser.close();
  }

  const results = {
    timestamp: new Date().toISOString(),
    url: APP_URL,
    consoleLogs,
    errors,
    networkErrors: networkLogs,
    summary: {
      consoleErrorCount: consoleLogs.filter(l => l.type === 'error').length,
      pageErrorCount: errors.filter(e => e.message && e.stack).length,
      requestFailureCount: errors.filter(e => e.url).length,
      networkErrorCount: networkLogs.length,
    },
  };

  writeFileSync(join(SCREENSHOT_DIR, 'complete-test-results.json'), JSON.stringify(results, null, 2));
  console.log('\n[BSX Test] === SUMMARY ===');
  console.log(`Console Errors: ${results.summary.consoleErrorCount}`);
  console.log(`Page Errors: ${results.summary.pageErrorCount}`);
  console.log(`Request Failures: ${results.summary.requestFailureCount}`);
  console.log(`Network Errors: ${results.summary.networkErrorCount}`);
  console.log(`Results saved to: ${SCREENSHOT_DIR}/complete-test-results.json`);

  return results;
}

testCompleteFlow().catch(console.error);
