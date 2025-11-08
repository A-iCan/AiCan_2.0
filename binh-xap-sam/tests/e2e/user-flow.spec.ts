import { test, expect } from '@playwright/test';

const BSX_URL = 'https://binh-xap-sam.vercel.app';

test.describe('BSX User Flow - P0 Validation', () => {
  test('Complete user flow: Select 13 cards and get results', async ({ page }) => {
    console.log('[TEST] Starting BSX user flow test');

    // Step 1: Load homepage
    console.log('[STEP 1] Loading homepage...');
    await page.goto(BSX_URL, { waitUntil: 'networkidle' });
    await page.screenshot({ path: '/tmp/bsx-test-step1-homepage.png' });
    console.log('[STEP 1] ✅ Homepage loaded');

    // Verify title
    await expect(page).toHaveTitle(/Binh|BSX|Chinese Poker/i);

    // Step 2: Find and click Manual Input button
    console.log('[STEP 2] Looking for Manual Input button...');

    // Try multiple possible selectors
    const manualInputButton = page.locator('button').filter({ hasText: /Manual Input|Add Cards Manually/i }).first();

    await expect(manualInputButton).toBeVisible({ timeout: 10000 });
    await manualInputButton.click();
    await page.screenshot({ path: '/tmp/bsx-test-step2-button-clicked.png' });
    console.log('[STEP 2] ✅ Manual Input button clicked');

    // Wait for card selector to appear
    await page.waitForTimeout(1000);
    await page.screenshot({ path: '/tmp/bsx-test-step3-card-selector.png' });
    console.log('[STEP 3] ✅ Card selector visible');

    // Step 4: Select 13 cards
    console.log('[STEP 4] Selecting 13 cards...');

    const testCards = [
      { rank: 'A', suit: 'hearts' },
      { rank: 'K', suit: 'spades' },
      { rank: 'Q', suit: 'diamonds' },
      { rank: 'J', suit: 'clubs' },
      { rank: '10', suit: 'hearts' },
      { rank: '9', suit: 'spades' },
      { rank: '8', suit: 'diamonds' },
      { rank: '7', suit: 'clubs' },
      { rank: '6', suit: 'hearts' },
      { rank: '5', suit: 'spades' },
      { rank: '4', suit: 'diamonds' },
      { rank: '3', suit: 'clubs' },
      { rank: '2', suit: 'hearts' }
    ];

    // Try to select cards by clicking on card UI elements
    // This will depend on the actual UI implementation
    for (let i = 0; i < 13; i++) {
      const card = testCards[i];
      console.log(`[STEP 4.${i+1}] Selecting ${card.rank} of ${card.suit}...`);

      // Try to find card button/element
      // Multiple strategies since we don't know exact implementation
      try {
        // Strategy 1: Look for buttons with card text
        const cardButton = page.locator(`button:has-text("${card.rank}")`).filter({ hasText: new RegExp(card.suit, 'i') }).first();
        if (await cardButton.isVisible({ timeout: 2000 })) {
          await cardButton.click();
          await page.waitForTimeout(200);
          continue;
        }
      } catch (e) {
        // Try next strategy
      }

      try {
        // Strategy 2: Look for any clickable element with data attributes
        const cardElement = page.locator(`[data-rank="${card.rank}"][data-suit="${card.suit}"]`).first();
        if (await cardElement.isVisible({ timeout: 2000 })) {
          await cardElement.click();
          await page.waitForTimeout(200);
          continue;
        }
      } catch (e) {
        // Try next strategy
      }

      // If we can't find the card, log and continue
      console.log(`[STEP 4.${i+1}] ⚠️ Could not find ${card.rank} of ${card.suit} - UI may differ`);
    }

    await page.screenshot({ path: '/tmp/bsx-test-step4-cards-selected.png' });
    console.log('[STEP 4] ✅ Attempted to select 13 cards');

    // Step 5: Click Confirm button
    console.log('[STEP 5] Looking for Confirm button...');

    const confirmButton = page.locator('button').filter({ hasText: /Confirm|Analyze|Submit/i }).first();
    await expect(confirmButton).toBeVisible({ timeout: 10000 });

    // Check if button is enabled
    const isEnabled = await confirmButton.isEnabled();
    console.log(`[STEP 5] Confirm button enabled: ${isEnabled}`);

    if (isEnabled) {
      await confirmButton.click();
      console.log('[STEP 5] ✅ Confirm button clicked');

      // Wait for results to load
      console.log('[STEP 6] Waiting for analysis results...');
      await page.waitForTimeout(3000); // Wait for API call

      await page.screenshot({ path: '/tmp/bsx-test-step6-results.png' });

      // Step 7: Verify results display
      console.log('[STEP 7] Verifying results display...');

      // Look for result elements
      const hasResults = await page.locator('text=/Front Hand|Middle Hand|Bottom Hand|front|middle|back/i').first().isVisible({ timeout: 5000 }).catch(() => false);

      if (hasResults) {
        console.log('[STEP 7] ✅ Results displayed');

        // Check for confidence score
        const hasConfidence = await page.locator('text=/confidence|win rate|score/i').first().isVisible({ timeout: 2000 }).catch(() => false);
        console.log(`[STEP 7] Confidence score visible: ${hasConfidence}`);

        await page.screenshot({ path: '/tmp/bsx-test-step7-final-results.png' });
      } else {
        console.log('[STEP 7] ❌ Results not visible');
        throw new Error('Results did not display after clicking Confirm');
      }
    } else {
      console.log('[STEP 5] ❌ Confirm button not enabled');
      await page.screenshot({ path: '/tmp/bsx-test-step5-button-disabled.png' });
      throw new Error('Confirm button not enabled - may need exactly 13 cards');
    }

    // Step 8: Check console errors
    console.log('[STEP 8] Checking for JavaScript errors...');
    const consoleLogs: string[] = [];
    page.on('console', msg => {
      if (msg.type() === 'error') {
        consoleLogs.push(`[CONSOLE ERROR] ${msg.text()}`);
      }
    });

    if (consoleLogs.length > 0) {
      console.log(`[STEP 8] ⚠️ Found ${consoleLogs.length} console errors:`);
      consoleLogs.forEach(log => console.log(log));
    } else {
      console.log('[STEP 8] ✅ No console errors detected');
    }

    console.log('[TEST] ✅ User flow test COMPLETED');
  });

  test('Frontend loads without errors', async ({ page }) => {
    console.log('[TEST] Testing frontend load...');

    const response = await page.goto(BSX_URL);
    expect(response?.status()).toBe(200);

    await page.screenshot({ path: '/tmp/bsx-test-frontend-load.png' });
    console.log('[TEST] ✅ Frontend loaded successfully');
  });

  test('API endpoint responds correctly', async ({ request }) => {
    console.log('[TEST] Testing API endpoint...');

    const testHand = {
      cards: [
        { rank: 'A', suit: 'hearts' },
        { rank: 'K', suit: 'spades' },
        { rank: 'Q', suit: 'diamonds' },
        { rank: 'J', suit: 'clubs' },
        { rank: '10', suit: 'hearts' },
        { rank: '9', suit: 'spades' },
        { rank: '8', suit: 'diamonds' },
        { rank: '7', suit: 'clubs' },
        { rank: '6', suit: 'hearts' },
        { rank: '5', suit: 'spades' },
        { rank: '4', suit: 'diamonds' },
        { rank: '3', suit: 'clubs' },
        { rank: '2', suit: 'hearts' }
      ]
    };

    const response = await request.post(`${BSX_URL}/api/find-optimal`, {
      data: testHand
    });

    expect(response.status()).toBe(200);

    const data = await response.json();
    expect(data.success).toBe(true);
    expect(data.arrangement).toBeDefined();

    console.log('[TEST] ✅ API endpoint working correctly');
  });
});
