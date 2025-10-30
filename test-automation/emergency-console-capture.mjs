#!/usr/bin/env node
import { chromium } from 'playwright';

console.log('🚨 EMERGENCY DIAGNOSTIC - CAPTURING REAL CONSOLE OUTPUT\n');

(async () => {
  const browser = await chromium.launch({ headless: false });
  const page = await browser.newPage();
  
  // Capture ALL console messages
  const consoleLogs = [];
  page.on('console', msg => {
    const text = msg.text();
    consoleLogs.push({ type: msg.type(), text });
    console.log(`[BROWSER ${msg.type().toUpperCase()}]`, text);
  });
  
  try {
    console.log('Opening app...');
    await page.goto('http://localhost:3003');
    await page.waitForLoadState('networkidle');
    
    console.log('\nGenerating story...');
    const textarea = await page.locator('textarea').first();
    await textarea.fill('A brave bunny finds magic');
    
    const button = await page.getByRole('button', { name: /make/i }).first();
    await button.click();
    
    console.log('\n⏳ Waiting for generation (watching console)...\n');
    
    await page.waitForFunction(() => {
      const store = window.useStoryStore?.getState?.();
      return store && !store.isLoading;
    }, { timeout: 120000 });
    
    console.log('\n✅ Generation complete. Analyzing...\n');
    
    // Get final state
    const result = await page.evaluate(() => {
      const store = window.useStoryStore?.getState?.();
      return {
        manifest: store?.manifest,
        error: store?.error,
        slides: store?.manifest?.slides?.map(s => ({
          hasImage: !!s.image,
          imageSize: s.image?.length || 0,
          hasAudio: !!s.audio,
          audioSize: s.audio?.length || 0
        }))
      };
    });
    
    console.log('FINAL STATE:');
    console.log(JSON.stringify(result, null, 2));
    
    console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
    console.log('CONSOLE MESSAGES CAPTURED:', consoleLogs.length);
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
    
    // Look for AI-related errors
    const aiLogs = consoleLogs.filter(l => l.text.includes('[CU2-AI]') || l.text.includes('generation'));
    console.log('AI-RELATED LOGS:', aiLogs.length);
    aiLogs.forEach(l => console.log(`  [${l.type}]`, l.text));
    
    // Look for errors
    const errors = consoleLogs.filter(l => l.type === 'error');
    console.log('\nERRORS:', errors.length);
    errors.forEach(l => console.log(`  ❌`, l.text));
    
    await browser.close();
    
  } catch (error) {
    console.error('\n❌ DIAGNOSTIC FAILED:', error.message);
    await browser.close();
    process.exit(1);
  }
})();
