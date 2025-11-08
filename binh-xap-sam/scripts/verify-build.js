#!/usr/bin/env node
/**
 * Build Verification Script
 * Verifies CSS is included in Vite build output
 * SOP v25.0 Compliant
 */

import { existsSync, readFileSync, readdirSync, statSync } from 'fs';
import { join } from 'path';
import { fileURLToPath } from 'url';
import { dirname } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const distDir = join(__dirname, '..', 'dist');

console.log('[BSX Build Verification] Starting...');
console.log(`[BSX Build Verification] Dist directory: ${distDir}`);

// Check if dist directory exists
if (!existsSync(distDir)) {
  console.error('[BSX Build Verification] ❌ FAILED: dist directory does not exist');
  console.error('[BSX Build Verification] Run "npm run build" first');
  process.exit(1);
}

// Check for index.html
const indexHtml = join(distDir, 'index.html');
if (!existsSync(indexHtml)) {
  console.error('[BSX Build Verification] ❌ FAILED: index.html not found in dist');
  process.exit(1);
}
console.log('[BSX Build Verification] ✅ index.html found');

// Check HTML references CSS
const htmlContent = readFileSync(indexHtml, 'utf-8');
if (!htmlContent.includes('.css') && !htmlContent.includes('stylesheet')) {
  console.warn('[BSX Build Verification] ⚠️  WARNING: No CSS reference found in index.html');
} else {
  console.log('[BSX Build Verification] ✅ CSS reference found in index.html');
}

// Check for CSS files in dist/assets
const assetsDir = join(distDir, 'assets');
if (existsSync(assetsDir)) {
  const files = readdirSync(assetsDir);
  const cssFiles = files.filter(f => f.endsWith('.css'));
  
  if (cssFiles.length === 0) {
    console.error('[BSX Build Verification] ❌ FAILED: No CSS files found in dist/assets');
    process.exit(1);
  }
  
  console.log(`[BSX Build Verification] ✅ Found ${cssFiles.length} CSS file(s):`);
  cssFiles.forEach(file => {
    const filePath = join(assetsDir, file);
    const stats = statSync(filePath);
    console.log(`[BSX Build Verification]   - ${file} (${(stats.size / 1024).toFixed(2)} KB)`);
    
    // Verify CSS contains Tailwind classes
    const cssContent = readFileSync(filePath, 'utf-8');
    if (cssContent.includes('tailwind') || cssContent.includes('@apply') || cssContent.length > 1000) {
      console.log(`[BSX Build Verification]   ✅ CSS appears to be processed (${cssContent.length} chars)`);
    } else {
      console.warn(`[BSX Build Verification]   ⚠️  WARNING: CSS may not be processed correctly`);
    }
  });
  
  // Check for JS files
  const jsFiles = files.filter(f => f.endsWith('.js'));
  if (jsFiles.length === 0) {
    console.error('[BSX Build Verification] ❌ FAILED: No JS files found in dist/assets');
    process.exit(1);
  }
  console.log(`[BSX Build Verification] ✅ Found ${jsFiles.length} JS file(s)`);
} else {
  console.error('[BSX Build Verification] ❌ FAILED: dist/assets directory does not exist');
  process.exit(1);
}

console.log('[BSX Build Verification] ✅ All checks passed!');
process.exit(0);

