/**
 * TASK 5: Extension E2E Tests (Skeleton)
 * Correlation: s23-extension-e2e-20251029
 * Owner: CU
 * Status: In Progress
 *
 * Purpose: Verify extension auto-detection + HTTP fallback
 * (NOT file:// URLs - Manifest V3 blocks those)
 */

import { test, expect, chromium, BrowserContext } from '@playwright/test';

const EXTENSION_PATH = '/Users/nguythe/Chrome_Extensions/aican-auto-extract';
const GEMINI_SHARE_URL = 'https://gemini.google.com/share/17aedd3a2d54';

test.describe('Extension E2E: Auto-Extract + Storybook', () => {
  let context: BrowserContext;

  test.beforeAll(async () => {
    // TODO: Launch Chrome with extension loaded
    // context = await chromium.launchPersistentContext(userDataDir, {
    //   headless: false,
    //   args: [
    //     `--disable-extensions-except=${EXTENSION_PATH}`,
    //     `--load-extension=${EXTENSION_PATH}`
    //   ]
    // });
  });

  test('should auto-detect Gemini URL and trigger extraction', async () => {
    // TODO: Navigate to Gemini storybook
    // const page = await context.newPage();
    // await page.goto(GEMINI_SHARE_URL);

    // TODO: Wait for auto-detect message to service worker
    // const extracted = await page.waitForFunction(() => {
    //   return window.__extracted;
    // }, { timeout: 30000 });

    // expect(extracted).toBeTruthy();
  });

  test('should fallback to HTTP viewer if file:// fails', async () => {
    // TODO: Verify service worker calls /api/extract
    // const requests = [];
    // page.on('request', req => {
    //   if (req.url().includes('/api/extract')) {
    //     requests.push(req);
    //   }
    // });

    // TODO: Verify viewer opens over HTTP, not file://
    // const [newPage] = await Promise.all([
    //   context.waitForEvent('page'),
    //   page.goto(GEMINI_SHARE_URL)
    // ]);

    // expect(newPage.url()).toMatch(/^https?:\/\//);
    // expect(newPage.url()).not.toMatch(/^file:\/\//);
  });

  test('should display storybook with images, audio, text', async () => {
    // TODO: Verify viewer page loads
    // const page = await context.newPage();
    // await page.goto('http://localhost:3000/viewer?path=...');

    // TODO: Verify storybook elements exist
    // await page.waitForSelector('[data-testid="storybook-page-1"]');
    // const title = await page.textContent('[data-testid="storybook-title"]');
    // expect(title).toBeTruthy();

    // TODO: Verify pagination works
    // await page.click('[data-testid="next-button"]');
    // const pageNum = await page.textContent('[data-testid="page-num"]');
    // expect(pageNum).toContain('2');
  });
});
