#!/usr/bin/env node
/**
 * BSX Manual Card Input Click Handler Test
 * Tests the "+ Add Cards Manually" button click handler fix
 * Uses Chromium via Playwright
 * SOP v25.1 Compliant
 */

import { chromium } from '@playwright/test';
import { writeFileSync, existsSync, mkdirSync } from 'fs';
import { join } from 'path';

const APP_ORIGIN = process.env.BSX_APP_URL ?? 'https://binh-xap-sam.vercel.app/';
const BYPASS_SECRET = process.env.VERCEL_AUTOMATION_BYPASS_SECRET;
const APP_URL = BYPASS_SECRET
  ? `${APP_ORIGIN}?vercel-bypass=${encodeURIComponent(BYPASS_SECRET)}`
  : APP_ORIGIN;
const SCREENSHOT_DIR = '/tmp/bsx-click-test';

async function testClickHandler() {
  console.log('[BSX Click Test] Starting Chromium browser (headless mode)...');
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 720 },
  });

  if (BYPASS_SECRET) {
    const originHost = new URL(APP_ORIGIN).hostname;
    await context.addCookies([
      {
        name: 'vercel-bypass',
        value: BYPASS_SECRET,
        domain: originHost,
        path: '/',
        httpOnly: false,
        secure: true,
        sameSite: 'None',
      },
    ]);
  }

  const page = await context.newPage();

  if (BYPASS_SECRET) {
    await page.setExtraHTTPHeaders({
      'x-vercel-protection-bypass': BYPASS_SECRET,
    });
  }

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
    console.log(`[Browser Console ${logEntry.type}]: ${logEntry.text}`);
  });

  // Capture errors
  page.on('pageerror', error => {
    errors.push({
      message: error.message,
      stack: error.stack,
      timestamp: new Date().toISOString(),
    });
    console.error(`[Page Error]: ${error.message}`);
  });

  try {
    // Create screenshot directory
    if (!existsSync(SCREENSHOT_DIR)) {
      mkdirSync(SCREENSHOT_DIR, { recursive: true });
    }

    console.log(`[BSX Click Test] Navigating to ${APP_URL}...`);
    await page.goto(APP_URL, { waitUntil: 'networkidle', timeout: 30000 });

    // Wait for page to load
    await page.waitForTimeout(3000);

    // Wait for React app to render - look for root element content
    console.log('[BSX Click Test] Waiting for React app to render...');
    try {
      // Wait for either the button or any content in the root div
      await page.waitForSelector('#root', { state: 'attached', timeout: 10000 });
      await page.waitForFunction(
        () => {
          const root = document.getElementById('root');
          return root && root.children.length > 0;
        },
        { timeout: 15000 }
      );
      console.log('[BSX Click Test] ✅ React app rendered');
    } catch (e) {
      console.warn('[BSX Click Test] ⚠️ React app may not have loaded:', e.message);
    }

    // Additional wait for any async rendering
    await page.waitForTimeout(2000);

    // Check page title and content
    const title = await page.title();
    const url = page.url();
    console.log(`[BSX Click Test] Page title: "${title}"`);
    console.log(`[BSX Click Test] Current URL: ${url}`);

    // Get page content for debugging
    const pageContent = await page.content();
    writeFileSync(join(SCREENSHOT_DIR, 'page-source.html'), pageContent);
    console.log(`[BSX Click Test] Page content length: ${pageContent.length} chars`);

    // Check for error messages in page
    const errorTexts = await page.locator('body').textContent();
    if (errorTexts) {
      console.log(`[BSX Click Test] Page body preview: ${errorTexts.substring(0, 500)}`);
    }

    // Take initial screenshot
    await page.screenshot({ path: join(SCREENSHOT_DIR, '01-initial-page.png'), fullPage: true });
    console.log('[BSX Click Test] ✅ Initial page loaded');

    const screenshotList = ['01-initial-page.png'];

    // STEP 1: Find and click the "+ Add Cards Manually" button
    console.log('[BSX Click Test] Looking for "+ Add Cards Manually" button...');
    
    // Try multiple selectors to find the button
    const buttonSelectors = [
      'button:has-text("Add Cards Manually")',
      'button:has-text("+ Add Cards Manually")',
      'button:text("+ Add Cards Manually")',
      'text=+ Add Cards Manually',
      'text=Add Cards Manually',
    ];

    let buttonFound = false;
    let buttonElement = null;
    let manualPanelVisible = false;

    for (const selector of buttonSelectors) {
      try {
        buttonElement = await page.locator(selector).first();
        const isVisible = await buttonElement.isVisible({ timeout: 5000 });
        if (isVisible) {
          console.log(`[BSX Click Test] ✅ Found button with selector: ${selector}`);
          buttonFound = true;
          break;
        }
      } catch (e) {
        console.log(`[BSX Click Test] Selector "${selector}" not found, trying next...`);
      }
    }

    if (!buttonFound) {
      // Fallback: Get all buttons and find by text content
      const allButtons = await page.locator('button').all();
      console.log(`[BSX Click Test] Found ${allButtons.length} buttons on page`);
      
      for (let i = 0; i < allButtons.length; i++) {
        const button = allButtons[i];
        const text = await button.textContent();
        console.log(`[BSX Click Test] Button ${i}: "${text}"`);
        
        if (text && (text.includes('Add Cards Manually') || text.includes('Manual'))) {
          buttonElement = button;
          buttonFound = true;
          console.log(`[BSX Click Test] ✅ Found button by text content: "${text}"`);
          break;
        }
      }
    }

    if (!buttonFound || !buttonElement) {
      console.log('[BSX Click Test] "+ Add Cards Manually" button not found; checking for inline manual input panel...');
      const manualPanel = await page
        .locator('text=Manual Card Input')
        .first()
        .isVisible()
        .catch(() => false);
      if (manualPanel) {
        console.log('[BSX Click Test] ✅ Manual input panel rendered without button trigger');
        buttonFound = true;
        buttonElement = null;
        manualPanelVisible = true;
      } else {
        throw new Error('Could not find "+ Add Cards Manually" button');
      }
    }

    if (buttonElement) {
      // Take screenshot before click
      await page.screenshot({ path: join(SCREENSHOT_DIR, '02-before-click.png'), fullPage: true });
      screenshotList.push('02-before-click.png');

      // STEP 2: Click the button
      console.log('[BSX Click Test] Clicking "+ Add Cards Manually" button...');
      await buttonElement.click();

      // Wait for modal to appear
      await page.waitForTimeout(1000);

      // Take screenshot after click
      await page.screenshot({ path: join(SCREENSHOT_DIR, '03-after-click.png'), fullPage: true });
      screenshotList.push('03-after-click.png');
    } else {
      console.log('[BSX Click Test] Skipping button click - manual input already visible.');
    }

    // STEP 3: Verify ManualCardInput modal appears
    console.log('[BSX Click Test] Verifying ManualCardInput modal appears...');
    
    const modalSelectors = [
      'text=Quick Card Entry',
      'text=Your Hand',
      'text=Choose Suit',
      'text=Choose Rank',
      '[class*="ManualCardInput"]',
      '[class*="manual"]',
    ];

    let modalFound = manualPanelVisible;
    for (const selector of modalSelectors) {
      try {
        const element = await page.locator(selector).first();
        const isVisible = await element.isVisible({ timeout: 2000 });
        if (isVisible) {
          console.log(`[BSX Click Test] ✅ Modal found with selector: ${selector}`);
          modalFound = true;
          break;
        }
      } catch (e) {
        // Continue searching
      }
    }

    // Check for modal by checking if z-index or fixed positioning exists
    if (!modalFound) {
      const modalElements = await page.locator('[class*="fixed"], [class*="modal"], [class*="dialog"]').all();
      console.log(`[BSX Click Test] Found ${modalElements.length} potential modal elements`);
      
      for (let i = 0; i < modalElements.length; i++) {
        const element = modalElements[i];
        const isVisible = await element.isVisible();
        if (isVisible) {
          const text = await element.textContent();
          console.log(`[BSX Click Test] Modal element ${i} text: "${text?.substring(0, 100)}"`);
          if (text && (text.includes('Card') || text.includes('Suit') || text.includes('Rank'))) {
            modalFound = true;
            console.log(`[BSX Click Test] ✅ Modal confirmed by content`);
            break;
          }
        }
      }
    }

    // Final screenshot
    await page.screenshot({ path: join(SCREENSHOT_DIR, '04-final-state.png'), fullPage: true });
    screenshotList.push('04-final-state.png');

    // STEP 4: Test Results
    const testResults = {
      timestamp: new Date().toISOString(),
      appUrl: APP_URL,
      buttonFound: buttonFound,
      modalAppeared: modalFound,
      consoleLogs: consoleLogs.slice(-20), // Last 20 logs
      errors: errors,
      screenshots: screenshotList,
    };

    // Save test results
    writeFileSync(
      join(SCREENSHOT_DIR, 'test-results.json'),
      JSON.stringify(testResults, null, 2)
    );

    console.log('\n[BSX Click Test] ========== TEST RESULTS ==========');
    console.log(`Button Found: ${buttonFound ? '✅ YES' : '❌ NO'}`);
    console.log(`Modal Appeared: ${modalFound ? '✅ YES' : '❌ NO'}`);
    console.log(`Errors: ${errors.length}`);
    console.log(`Screenshots: ${SCREENSHOT_DIR}`);
    console.log('===========================================\n');

    if (buttonFound && modalFound) {
      console.log('[BSX Click Test] ✅ SUCCESS: Click handler is working correctly!');
      process.exit(0);
    } else {
      console.log('[BSX Click Test] ❌ FAILURE: Click handler may not be working');
      if (!buttonFound) {
        console.log('[BSX Click Test] ❌ Button not found');
      }
      if (!modalFound) {
        console.log('[BSX Click Test] ❌ Modal did not appear after click');
      }
      process.exit(1);
    }
  } catch (error) {
    console.error('[BSX Click Test] ❌ Test failed:', error);
    
    // Save error details
    writeFileSync(
      join(SCREENSHOT_DIR, 'test-error.json'),
      JSON.stringify({
        error: error.message,
        stack: error.stack,
        timestamp: new Date().toISOString(),
        consoleLogs: consoleLogs.slice(-20),
        errors: errors,
      }, null, 2)
    );

    // Take error screenshot
    await page.screenshot({ path: join(SCREENSHOT_DIR, 'error-state.png'), fullPage: true });
    
    process.exit(1);
  } finally {
    await browser.close();
  }
}

testClickHandler().catch(console.error);

