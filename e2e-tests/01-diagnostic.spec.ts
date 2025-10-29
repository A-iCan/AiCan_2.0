import { test, expect } from '@playwright/test';

/**
 * AUTOMATED DIAGNOSTIC TEST
 * Checks store state, manifest, and DOM rendering
 * Zero manual steps - fully automated
 */
test.describe('AiCan Read Diagnostic', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');
  });

  test('01 - Store exists and is accessible', async ({ page }) => {
    const storeExists = await page.evaluate(() => {
      return typeof window.useStoryStore !== 'undefined';
    });
    
    expect(storeExists).toBe(true);
  });

  test('02 - Generate story and check store', async ({ page }) => {
    // Fill prompt - use actual textarea selector
    const promptInput = page.locator('textarea[placeholder*="example"], textarea[placeholder*="astronaut"], textarea').first();
    await promptInput.fill('A brave bunny goes trick-or-treating');
    
    // Click generate button
    const generateButton = page.getByRole('button', { name: /make|generate|create/i }).first();
    await generateButton.click();
    
    // Wait for loading to complete (up to 30 seconds)
    await page.waitForFunction(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return !store?.isLoading;
    }, { timeout: 30000 });
    
    // Check store state
    const storeState = await page.evaluate(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return {
        hasManifest: !!store?.manifest,
        slidesCount: store?.manifest?.slides?.length || 0,
        pagesCount: store?.storyPages?.length || 0,
        firstSlide: store?.manifest?.slides?.[0] || null,
        firstPage: store?.storyPages?.[0] || null,
      };
    });
    
    console.log('Store State:', JSON.stringify(storeState, null, 2));
    
    // Assertions
    expect(storeState.hasManifest || storeState.pagesCount > 0).toBe(true);
    
    if (storeState.slidesCount > 0) {
      expect(storeState.firstSlide).toBeTruthy();
      expect(storeState.firstSlide.caption || storeState.firstSlide.text).toBeTruthy();
    } else if (storeState.pagesCount > 0) {
      expect(storeState.firstPage).toBeTruthy();
      expect(storeState.firstPage.text).toBeTruthy();
    }
  });

  test('03 - Check if images exist in store', async ({ page }) => {
    // Generate story first
    const promptInput = page.locator('input[placeholder*="story"], textarea[placeholder*="story"]').first();
    await promptInput.fill('A brave bunny');
    
    const generateButton = page.getByRole('button', { name: /make|generate|create/i }).first();
    await generateButton.click();
    
    await page.waitForFunction(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return !store?.isLoading;
    }, { timeout: 30000 });
    
    // Check images in store
    const imageStatus = await page.evaluate(() => {
      const store = (window as any).useStoryStore?.getState?.();
      const slides = store?.manifest?.slides || [];
      const pages = store?.storyPages || [];
      
      return {
        manifestSlides: slides.map((s: any) => ({
          hasImage: !!s.image,
          imagePrefix: s.image?.slice(0, 30),
          hasAudio: !!s.audio,
          audioPrefix: s.audio?.slice(0, 30),
        })),
        storyPages: pages.map((p: any) => ({
          hasImageUrl: !!p.imageUrl,
          imagePrefix: p.imageUrl?.slice(0, 30),
          hasAudioData: !!p.audioData,
          audioPrefix: p.audioData?.slice(0, 30),
        })),
      };
    });
    
    console.log('Image Status:', JSON.stringify(imageStatus, null, 2));
    
    // Check at least one source has images
    const hasImagesInManifest = imageStatus.manifestSlides.some((s: any) => s.hasImage);
    const hasImagesInPages = imageStatus.storyPages.some((p: any) => p.hasImageUrl);
    
    expect(hasImagesInManifest || hasImagesInPages).toBe(true);
  });

  test('04 - Check if images render in DOM', async ({ page }) => {
    // Generate story
    const promptInput = page.locator('input[placeholder*="story"], textarea[placeholder*="story"]').first();
    await promptInput.fill('A brave bunny');
    
    const generateButton = page.getByRole('button', { name: /make|generate|create/i }).first();
    await generateButton.click();
    
    await page.waitForFunction(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return !store?.isLoading;
    }, { timeout: 30000 });
    
    // Wait a bit for rendering
    await page.waitForTimeout(1000);
    
    // Check DOM
    const domStatus = await page.evaluate(() => {
      const imgElements = document.querySelectorAll('img.page-image, img[alt*="llustration"], img[src*="data:image"]');
      const audioElements = document.querySelectorAll('audio');
      
      return {
        imageElementsCount: imgElements.length,
        audioElementsCount: audioElements.length,
        firstImage: imgElements[0] ? {
          exists: true,
          src: (imgElements[0] as HTMLImageElement).src?.slice(0, 50),
          complete: (imgElements[0] as HTMLImageElement).complete,
          naturalWidth: (imgElements[0] as HTMLImageElement).naturalWidth,
          naturalHeight: (imgElements[0] as HTMLImageElement).naturalHeight,
        } : null,
        firstAudio: audioElements[0] ? {
          exists: true,
          src: (audioElements[0] as HTMLAudioElement).src?.slice(0, 50),
          readyState: (audioElements[0] as HTMLAudioElement).readyState,
        } : null,
      };
    });
    
    console.log('DOM Status:', JSON.stringify(domStatus, null, 2));
    
    // Assertions
    expect(domStatus.imageElementsCount).toBeGreaterThan(0);
    
    if (domStatus.firstImage) {
      expect(domStatus.firstImage.src).toBeTruthy();
      expect(domStatus.firstImage.src).toContain('data:image');
    }
  });

  test('05 - Full diagnostic report', async ({ page }) => {
    // Generate story
    const promptInput = page.locator('input[placeholder*="story"], textarea[placeholder*="story"]').first();
    await promptInput.fill('Test story for diagnostic');
    
    const generateButton = page.getByRole('button', { name: /make|generate|create/i }).first();
    await generateButton.click();
    
    await page.waitForFunction(() => {
      const store = (window as any).useStoryStore?.getState?.();
      return !store?.isLoading;
    }, { timeout: 30000 });
    
    await page.waitForTimeout(1000);
    
    // Complete diagnostic
    const fullDiagnostic = await page.evaluate(() => {
      const store = (window as any).useStoryStore?.getState?.();
      const manifest = store?.manifest;
      const pages = store?.storyPages;
      const imgElements = document.querySelectorAll('img.page-image, img[alt*="llustration"], img[src*="data:image"]');
      const audioElements = document.querySelectorAll('audio');
      
      return {
        timestamp: new Date().toISOString(),
        store: {
          exists: !!store,
          isLoading: store?.isLoading,
          manifest: {
            exists: !!manifest,
            slidesCount: manifest?.slides?.length || 0,
            title: manifest?.title,
          },
          storyPages: {
            count: pages?.length || 0,
          },
        },
        dom: {
          imageElements: imgElements.length,
          audioElements: audioElements.length,
          firstImageSrc: (imgElements[0] as HTMLImageElement)?.src?.slice(0, 50),
          firstAudioSrc: (audioElements[0] as HTMLAudioElement)?.src?.slice(0, 50),
        },
        diagnosis: {
          dataInStore: (manifest?.slides?.length > 0) || (pages?.length > 0),
          imagesInDOM: imgElements.length > 0,
          audioInDOM: audioElements.length > 0,
          imagesRendering: imgElements.length > 0 && (imgElements[0] as HTMLImageElement)?.naturalWidth > 0,
        },
      };
    });
    
    console.log('\n=== FULL DIAGNOSTIC REPORT ===');
    console.log(JSON.stringify(fullDiagnostic, null, 2));
    console.log('==============================\n');
    
    // Write to file for review
    const fs = require('fs');
    const path = require('path');
    fs.writeFileSync(
      path.join(process.cwd(), 'test-results', 'diagnostic-report.json'),
      JSON.stringify(fullDiagnostic, null, 2)
    );
    
    // Assertions
    expect(fullDiagnostic.diagnosis.dataInStore).toBe(true);
  });
});

