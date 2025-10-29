#!/usr/bin/env node
/**
 * CU2 - Full Flow Validation
 * Tests: API (text) → Store (AI enrichment) → Manifest (complete)
 * Requires: Browser automation to access store
 */

import { chromium } from 'playwright';

console.log('🧪 AiDSM Full Flow Validation\n');

(async () => {
  const browser = await chromium.launch({ headless: false });
  const page = await browser.newPage();
  
  try {
    console.log('1️⃣  Opening app...');
    await page.goto('http://localhost:3003');
    await page.waitForLoadState('networkidle');
    
    console.log('2️⃣  Filling prompt...');
    const textarea = await page.locator('textarea').first();
    await textarea.fill('A tiny bunny finds a magic carrot');
    
    console.log('3️⃣  Generating story (AI enrichment will happen)...');
    const button = await page.getByRole('button', { name: /make/i }).first();
    await button.click();
    
    console.log('⏳ Waiting for generation + AI enrichment (may take 30-60s)...');
    
    // Wait for loading to complete
    await page.waitForFunction(() => {
      const store = window.useStoryStore?.getState?.();
      return store && !store.isLoading;
    }, { timeout: 90000 });
    
    console.log('4️⃣  Checking results...\n');
    
    // Get manifest from store
    const result = await page.evaluate(() => {
      const store = window.useStoryStore?.getState?.();
      const manifest = store?.manifest;
      const slides = manifest?.slides || [];
      
      return {
        title: manifest?.title,
        slideCount: slides.length,
        firstSlide: slides[0] ? {
          hasImage: !!slides[0].image,
          imageSize: slides[0].image?.length || 0,
          imagePrefix: slides[0].image?.slice(0, 50),
          hasAudio: !!slides[0].audio,
          audioSize: slides[0].audio?.length || 0,
          audioPrefix: slides[0].audio?.slice(0, 50),
          caption: slides[0].caption?.slice(0, 80)
        } : null
      };
    });
    
    console.log('RESULTS:');
    console.log('  Title:', result.title);
    console.log('  Slides:', result.slideCount);
    console.log('');
    
    if (result.firstSlide) {
      const { firstSlide: s } = result;
      console.log('FIRST SLIDE:');
      console.log('  Caption:', s.caption + '...');
      console.log('');
      console.log('  Image:');
      console.log('    exists:', s.hasImage ? '✅' : '❌');
      console.log('    size:', s.imageSize, 'chars');
      console.log('    type:', s.imageSize > 10000 ? '🎨 AI (large)' : '🟦 Placeholder (small)');
      console.log('    prefix:', s.imagePrefix);
      console.log('');
      console.log('  Audio:');
      console.log('    exists:', s.hasAudio ? '✅' : '❌');
      console.log('    size:', s.audioSize, 'chars');
      console.log('    type:', s.audioSize > 300000 ? '🎵 AI Narration' : s.audioSize > 100000 ? '🔊 Beep/Short' : '❓ Unknown');
      console.log('    prefix:', s.audioPrefix);
      console.log('');
      
      // Verdict
      console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
      const imageIsAI = s.imageSize > 10000;
      const audioIsAI = s.audioSize > 300000;
      
      if (imageIsAI && audioIsAI) {
        console.log('✅ SUCCESS: AI generation FULLY WORKING!');
        console.log('VERDICT: KEEP ⭐⭐⭐ (exp-028 validated)');
        await browser.close();
        process.exit(0);
      } else if (imageIsAI || audioIsAI) {
        console.log('⚠️  PARTIAL: Some AI generation working');
        console.log('VERDICT: INTEGRATE 🔧 (needs debugging)');
        await browser.close();
        process.exit(2);
      } else {
        console.log('❌ STILL PLACEHOLDERS: AI generation not enabled');
        console.log('VERDICT: OMIT ❌ (rollback, try different approach)');
        await browser.close();
        process.exit(1);
      }
    }
    
  } catch (error) {
    console.error('❌ Test failed:', error.message);
    await browser.close();
    process.exit(1);
  }
})();

