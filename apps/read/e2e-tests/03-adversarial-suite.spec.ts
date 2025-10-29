import { test, expect } from '@playwright/test';

/**
 * ADVERSARIAL TEST SUITE v1.0
 * Per GG SOP v23 - Tests known failure modes and resilience
 * Zero-regression guarantee through chaos engineering
 */

test.describe('Adversarial Test Suite - Resilience Validation', () => {
  
  test('ADV-001: API timeout handling', async ({ page }) => {
    // Mock slow API to test timeout resilience
    await page.route('**/api/generateStory', route => {
      setTimeout(() => route.fulfill({
        status: 504,
        body: JSON.stringify({ error: 'Gateway timeout' })
      }), 65000); // Exceeds typical timeout
    });
    
    await page.goto('/');
    const textarea = page.locator('textarea').first();
    await textarea.fill('Test timeout');
    
    const button = page.getByRole('button', { name: /make/i }).first();
    await button.click();
    
    // Should show error gracefully, not crash
    await page.waitForTimeout(3000);
    
    const hasError = await page.evaluate(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return !!store?.error;
    });
    
    expect(hasError).toBe(true); // Should handle error gracefully
  });

  test('ADV-002: API rate limit handling', async ({ page }) => {
    await page.route('**/api/generateStory', route => route.fulfill({
      status: 429,
      body: JSON.stringify({ error: 'Rate limit exceeded' })
    }));
    
    await page.goto('/');
    const textarea = page.locator('textarea').first();
    await textarea.fill('Test rate limit');
    
    const button = page.getByRole('button', { name: /make/i }).first();
    await button.click();
    
    await page.waitForTimeout(2000);
    
    // Should show user-friendly error
    const errorMessage = await page.evaluate(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return store?.error || '';
    });
    
    expect(errorMessage).toContain('429');
  });

  test('ADV-003: Malformed API response handling', async ({ page }) => {
    await page.route('**/api/generateStory', route => route.fulfill({
      status: 200,
      body: '{"invalid": "json structure"' // Malformed JSON
    }));
    
    await page.goto('/');
    const textarea = page.locator('textarea').first();
    await textarea.fill('Test malformed response');
    
    const button = page.getByRole('button', { name: /make/i }).first();
    await button.click();
    
    await page.waitForTimeout(2000);
    
    // Should handle gracefully
    const hasError = await page.evaluate(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return !!store?.error;
    });
    
    expect(hasError).toBe(true);
  });

  test('ADV-004: Empty prompt rejection', async ({ page }) => {
    await page.goto('/');
    
    const button = page.getByRole('button', { name: /make/i }).first();
    const isDisabled = await button.isDisabled();
    
    // Button should be disabled with empty prompt
    expect(isDisabled).toBe(true);
  });

  test('ADV-005: Extremely long prompt handling', async ({ page }) => {
    await page.goto('/');
    
    const longPrompt = 'A'.repeat(2000); // 2000 character prompt
    const textarea = page.locator('textarea').first();
    await textarea.fill(longPrompt);
    
    const button = page.getByRole('button', { name: /make/i }).first();
    await button.click();
    
    // Should either succeed or fail gracefully (no crash)
    await page.waitForFunction(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return !store?.isLoading;
    }, { timeout: 60000 });
    
    const state = await page.evaluate(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return {
        hasManifest: !!store?.manifest,
        hasError: !!store?.error
      };
    });
    
    // Either succeeded OR showed error (no crash)
    expect(state.hasManifest || state.hasError).toBe(true);
  });

  test('ADV-006: Special characters sanitization', async ({ page }) => {
    await page.goto('/');
    
    const prompt = '<script>alert("xss")</script> & "quotes" \'apostrophes\'';
    const textarea = page.locator('textarea').first();
    await textarea.fill(prompt);
    
    const button = page.getByRole('button', { name: /make/i }).first();
    await button.click();
    
    await page.waitForFunction(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return !store?.isLoading;
    }, { timeout: 30000 });
    
    // Check for XSS in generated content
    const hasXSS = await page.evaluate(() => {
      return document.body.innerHTML.includes('<script>');
    });
    
    expect(hasXSS).toBe(false); // Should sanitize
  });

  test('ADV-007: Network failure resilience', async ({ page }) => {
    await page.route('**/api/generateStory', route => route.abort('failed'));
    
    await page.goto('/');
    const textarea = page.locator('textarea').first();
    await textarea.fill('Test network failure');
    
    const button = page.getByRole('button', { name: /make/i }).first();
    await button.click();
    
    await page.waitForTimeout(2000);
    
    const hasError = await page.evaluate(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return !!store?.error;
    });
    
    expect(hasError).toBe(true);
  });

  test('ADV-008: AI generation fallback to placeholders', async ({ page }) => {
    // Don't mock - let real API run but AI might fail
    await page.goto('/');
    
    const textarea = page.locator('textarea').first();
    await textarea.fill('Test AI fallback');
    
    const button = page.getByRole('button', { name: /make/i }).first();
    await button.click();
    
    await page.waitForFunction(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return !store?.isLoading;
    }, { timeout: 90000 }); // AI generation takes longer
    
    const result = await page.evaluate(() => {
      const store = (window as any).useStoryStore?.getState?.();
      const slides = store?.manifest?.slides || [];
      return {
        hasSlides: slides.length > 0,
        allHaveImages: slides.every(s => !!s.image),
        allHaveAudio: slides.every(s => !!s.audio)
      };
    });
    
    // Even if AI fails, placeholders should ensure content exists
    expect(result.hasSlides).toBe(true);
    expect(result.allHaveImages).toBe(true);
    expect(result.allHaveAudio).toBe(true);
  });
});

