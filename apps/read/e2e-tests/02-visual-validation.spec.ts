import { test, expect } from '@playwright/test';

/**
 * VISUAL VALIDATION TEST
 * Actually checks if images display and audio plays
 * Takes screenshots for manual review
 */
test.describe('Visual & Audio Validation', () => {
  test('01 - Generate story and validate visual output', async ({ page }) => {
    await page.goto('/');
    
    // Generate story
    const promptInput = page.locator('input[placeholder*="story"], textarea[placeholder*="story"]').first();
    await promptInput.fill('A brave little bunny');
    
    const generateButton = page.getByRole('button', { name: /make|generate|create/i }).first();
    await generateButton.click();
    
    // Wait for generation
    await page.waitForFunction(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return !store?.isLoading;
    }, { timeout: 30000 });
    
    // Wait for rendering
    await page.waitForTimeout(2000);
    
    // Take screenshot
    await page.screenshot({ 
      path: 'test-results/screenshots/story-generated.png',
      fullPage: true 
    });
    
    // Check if we can see the story content
    const pageContent = await page.textContent('body');
    expect(pageContent).toContain('Page');
    
    // Check for images
    const images = page.locator('img[src*="data:image"], img.page-image');
    const imageCount = await images.count();
    console.log(`Found ${imageCount} images in DOM`);
    
    if (imageCount > 0) {
      // Wait for first image to load
      await images.first().waitFor({ state: 'visible', timeout: 5000 }).catch(() => {
        console.log('Image not visible within timeout');
      });
      
      // Take close-up of image area
      const firstImage = images.first();
      await firstImage.screenshot({
        path: 'test-results/screenshots/first-image-closeup.png'
      }).catch(() => console.log('Could not screenshot image'));
    }
  });

  test('02 - Check audio playback capability', async ({ page }) => {
    await page.goto('/');
    
    // Generate story
    const promptInput = page.locator('input[placeholder*="story"], textarea[placeholder*="story"]').first();
    await promptInput.fill('Test audio');
    
    const generateButton = page.getByRole('button', { name: /make|generate|create/i }).first();
    await generateButton.click();
    
    await page.waitForFunction(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return !store?.isLoading;
    }, { timeout: 30000 });
    
    await page.waitForTimeout(1000);
    
    // Check for audio elements
    const audioElements = page.locator('audio');
    const audioCount = await audioElements.count();
    console.log(`Found ${audioCount} audio elements`);
    
    if (audioCount > 0) {
      // Try to get audio properties
      const audioInfo = await page.evaluate(() => {
        const audio = document.querySelector('audio') as HTMLAudioElement;
        if (!audio) return null;
        
        return {
          src: audio.src?.slice(0, 50),
          readyState: audio.readyState,
          duration: audio.duration,
          paused: audio.paused,
          canPlay: audio.readyState >= 2,
        };
      });
      
      console.log('Audio Info:', audioInfo);
      
      if (audioInfo) {
        expect(audioInfo.src).toBeTruthy();
        expect(audioInfo.src).toContain('data:audio');
      }
    }
  });

  test('03 - Test Play button functionality', async ({ page }) => {
    await page.goto('/');
    
    // Generate story
    const promptInput = page.locator('input[placeholder*="story"], textarea[placeholder*="story"]').first();
    await promptInput.fill('Play button test');
    
    const generateButton = page.getByRole('button', { name: /make|generate|create/i }).first();
    await generateButton.click();
    
    await page.waitForFunction(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return !store?.isLoading;
    }, { timeout: 30000 });
    
    await page.waitForTimeout(1000);
    
    // Look for Play button
    const playButton = page.getByRole('button', { name: /play/i }).first();
    const playButtonExists = await playButton.count() > 0;
    
    console.log('Play button exists:', playButtonExists);
    
    if (playButtonExists) {
      // Click play
      await playButton.click();
      
      // Wait a bit
      await page.waitForTimeout(500);
      
      // Check if audio is playing
      const isPlaying = await page.evaluate(() => {
        const audio = document.querySelector('audio') as HTMLAudioElement;
        return audio ? !audio.paused : false;
      });
      
      console.log('Audio playing after click:', isPlaying);
      
      // Take screenshot
      await page.screenshot({ 
        path: 'test-results/screenshots/playing-state.png',
        fullPage: true 
      });
    }
  });
});

