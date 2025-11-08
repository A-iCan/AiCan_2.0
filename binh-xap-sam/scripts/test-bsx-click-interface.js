#!/usr/bin/env node
/**
 * BSX Click-Based Manual Input Test
 * Tests the actual UI: click suit + rank buttons
 */

import { chromium } from '@playwright/test';
import { writeFileSync } from 'fs';
import { join } from 'path';

const APP_URL = 'https://binh-xap-sam.vercel.app/';
const SCREENSHOT_DIR = '/tmp/bsx-test';

async function testClickInterface() {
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

    // Modal should already be visible (based on HTML structure)
    console.log('[BSX Test] Checking if modal is visible...');
    const modal = await page.$('.fixed.inset-0');
    if (modal) {
      const isVisible = await modal.isVisible();
      console.log(`[BSX Test] Modal visible: ${isVisible}`);
    }

    // Test cards: As Kd Qh Js 10c 9s 8h 7d 6c 5s 4h 3d 2c
    const testCards = [
      { suit: 'Spades', rank: 'A' },
      { suit: 'Diamonds', rank: 'K' },
      { suit: 'Hearts', rank: 'Q' },
      { suit: 'Spades', rank: 'J' },
      { suit: 'Clubs', rank: 'T' },
      { suit: 'Spades', rank: '9' },
      { suit: 'Hearts', rank: '8' },
      { suit: 'Diamonds', rank: '7' },
      { suit: 'Clubs', rank: '6' },
      { suit: 'Spades', rank: '5' },
      { suit: 'Hearts', rank: '4' },
      { suit: 'Diamonds', rank: '3' },
      { suit: 'Clubs', rank: '2' },
    ];

    console.log('[BSX Test] Adding cards via click interface...');
    for (let i = 0; i < testCards.length; i++) {
      const card = testCards[i];
      console.log(`[BSX Test] Adding card ${i+1}/13: ${card.rank}${card.suit[0]}`);

      // Click suit button
      const suitButton = await page.$(`button:has-text("${card.suit}")`);
      if (suitButton) {
        await suitButton.click();
        await page.waitForTimeout(200);
      } else {
        console.error(`[BSX Test] Suit button not found: ${card.suit}`);
      }

      // Click rank button
      const rankButton = await page.$(`button:has-text("${card.rank}")`);
      if (rankButton) {
        await rankButton.click();
        await page.waitForTimeout(200);
      } else {
        console.error(`[BSX Test] Rank button not found: ${card.rank}`);
      }

      // Check card count
      const handCount = await page.$eval('h3:has-text("Your Hand")', el => {
        const text = el.textContent || '';
        const match = text.match(/(\d+)\/13/);
        return match ? parseInt(match[1]) : 0;
      }).catch(() => 0);
      console.log(`[BSX Test] Cards added: ${handCount}/13`);

      if (i === 6) {
        await page.screenshot({ path: join(SCREENSHOT_DIR, '02-halfway.png'), fullPage: true });
      }
    }

    await page.screenshot({ path: join(SCREENSHOT_DIR, '03-all-cards-added.png'), fullPage: true });

    // Check if submit button is enabled
    const submitButton = await page.$('button:has-text("Add 13 cards to continue"), button:has-text("Analyze")');
    if (submitButton) {
      const isDisabled = await submitButton.isDisabled();
      console.log(`[BSX Test] Submit button disabled: ${isDisabled}`);
      
      if (!isDisabled) {
        console.log('[BSX Test] Clicking submit button...');
        await submitButton.click();
        await page.waitForTimeout(5000); // Wait for API call
        await page.screenshot({ path: join(SCREENSHOT_DIR, '04-after-submit.png'), fullPage: true });
      } else {
        console.warn('[BSX Test] Submit button is still disabled after adding 13 cards');
      }
    }

    await page.waitForTimeout(2000);
    await page.screenshot({ path: join(SCREENSHOT_DIR, '05-final.png'), fullPage: true });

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

  writeFileSync(join(SCREENSHOT_DIR, 'click-interface-results.json'), JSON.stringify(results, null, 2));
  console.log('\n[BSX Test] === SUMMARY ===');
  console.log(`Console Errors: ${results.summary.consoleErrorCount}`);
  console.log(`Page Errors: ${results.summary.pageErrorCount}`);
  console.log(`Request Failures: ${results.summary.requestFailureCount}`);
  console.log(`Network Errors: ${results.summary.networkErrorCount}`);
  console.log(`Results saved to: ${SCREENSHOT_DIR}/click-interface-results.json`);

  return results;
}

testClickInterface().catch(console.error);
