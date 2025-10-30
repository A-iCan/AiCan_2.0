#!/usr/bin/env node

/**
 * Enhance Manifest - Extract Text & Detect Language
 * 
 * Reads the extracted storybook, extracts text from each page,
 * detects language, and creates OpenStoryManifest format
 */

import { chromium } from 'playwright';
import { readFileSync, writeFileSync, existsSync } from 'fs';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const PACKAGE_DIR = join(__dirname, 'COMPLETE-PACKAGE-FINAL');
const INDEX_HTML = join(PACKAGE_DIR, 'index.html');
const MANIFEST_OUT = join(PACKAGE_DIR, 'manifest-enhanced.json');

console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log('📚 ENHANCING MANIFEST WITH TEXT & LANGUAGE');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

// Simple language detection (heuristic)
function detectLanguage(text) {
  const sample = text.toLowerCase().slice(0, 200);
  
  // French indicators
  const frenchWords = ['le', 'la', 'les', 'un', 'une', 'des', 'et', 'est', 'sont', 'avec', 'dans', 'pour', 'sur'];
  const frenchCount = frenchWords.filter(w => new RegExp(`\\b${w}\\b`).test(sample)).length;
  
  // English indicators
  const englishWords = ['the', 'a', 'an', 'and', 'is', 'are', 'with', 'in', 'on', 'for', 'to'];
  const englishCount = englishWords.filter(w => new RegExp(`\\b${w}\\b`).test(sample)).length;
  
  // Spanish indicators
  const spanishWords = ['el', 'la', 'los', 'las', 'un', 'una', 'y', 'es', 'con', 'en', 'para'];
  const spanishCount = spanishWords.filter(w => new RegExp(`\\b${w}\\b`).test(sample)).length;
  
  const scores = {
    fr: frenchCount,
    en: englishCount,
    es: spanishCount
  };
  
  const winner = Object.entries(scores).sort((a, b) => b[1] - a[1])[0];
  
  return winner[1] > 2 ? winner[0] : 'en'; // default to English
}

async function extractTextFromPages() {
  if (!existsSync(INDEX_HTML)) {
    console.error('❌ index.html not found!');
    process.exit(1);
  }
  
  console.log('🌐 Launching browser...');
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  
  // Load the extracted HTML
  await page.goto(`file://${INDEX_HTML}`);
  console.log('✅ Loaded index.html\n');
  
  // Wait for content
  await page.waitForTimeout(2000);
  
  // Extract title
  const title = await page.locator('h1').first().textContent().catch(() => 'Untitled Story');
  console.log(`📖 Title: ${title}`);
  
  // Detect title language
  const titleLang = detectLanguage(title);
  console.log(`🌐 Title Language: ${titleLang}\n`);
  
  // Extract pages
  const slides = [];
  let pageNum = 1;
  
  // Try to find all pages
  // Gemini storybooks typically have divs with data-page attributes or similar
  const pageElements = await page.locator('[data-page], .page, .slide').all();
  
  if (pageElements.length === 0) {
    console.log('⚠️  No structured pages found, extracting visible text...');
    
    // Fallback: extract all paragraphs
    const paragraphs = await page.locator('p, .text, .caption').allTextContents();
    
    for (let i = 0; i < Math.max(13, paragraphs.length); i++) {
      const text = paragraphs[i] || '';
      const lang = text ? detectLanguage(text) : titleLang;
      
      slides.push({
        id: String(i + 1),
        title: `Page ${i + 1}`,
        text: text.trim(),
        image: `assets/image_${String(i + 1).padStart(2, '0')}.png`,
        audio: `assets/audio_${String(i + 1).padStart(2, '0')}.ogg`,
        language: lang,
        durationSec: 4.0
      });
      
      console.log(`   Page ${i + 1}: "${text.slice(0, 50)}..." (${lang})`);
    }
  } else {
    console.log(`📄 Found ${pageElements.length} pages, extracting...\n`);
    
    for (const el of pageElements) {
      const text = await el.textContent();
      const lang = detectLanguage(text);
      
      slides.push({
        id: String(pageNum),
        title: `Page ${pageNum}`,
        text: text.trim(),
        image: `assets/image_${String(pageNum).padStart(2, '0')}.png`,
        audio: `assets/audio_${String(pageNum).padStart(2, '0')}.ogg`,
        language: lang,
        durationSec: 4.0
      });
      
      console.log(`   Page ${pageNum}: "${text.slice(0, 50)}..." (${lang})`);
      pageNum++;
    }
  }
  
  await browser.close();
  
  // Create OpenStoryManifest
  const manifest = {
    version: '1.0',
    format: 'OpenStoryManifest',
    title: title.trim(),
    author: 'Gemini AI',
    language: titleLang,
    createdAt: new Date().toISOString(),
    sourceUrl: 'https://gemini.google.com/share/b3c73940a8ed',
    slides: slides,
    meta: {
      extractor: 'gemini-playwright-v2',
      extractedAt: new Date().toISOString(),
      totalSlides: slides.length,
      languageMix: [...new Set(slides.map(s => s.language))].join(', ')
    }
  };
  
  // Save enhanced manifest
  writeFileSync(MANIFEST_OUT, JSON.stringify(manifest, null, 2));
  
  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('✅ ENHANCED MANIFEST CREATED!');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  console.log(`📄 File: ${MANIFEST_OUT}`);
  console.log(`📚 Title: ${manifest.title}`);
  console.log(`🌐 Language: ${manifest.language}`);
  console.log(`📖 Slides: ${manifest.slides.length}`);
  console.log(`🎭 Language Mix: ${manifest.meta.languageMix}`);
  console.log('\n');
  
  // Check for language mismatches
  const uniqueLangs = [...new Set(slides.map(s => s.language))];
  if (uniqueLangs.length > 1) {
    console.log('⚠️  LANGUAGE MISMATCH DETECTED!');
    console.log(`   Title: ${titleLang}`);
    console.log(`   Text: ${uniqueLangs.join(', ')}`);
    console.log(`   Audio: Unknown (need to check manually)`);
    console.log('\n💡 RECOMMENDATION:');
    console.log('   - Check audio language manually');
    console.log('   - Consider re-generating audio to match text');
    console.log('   - Or translate text to match audio\n');
  }
}

extractTextFromPages().catch(err => {
  console.error('❌ Error:', err);
  process.exit(1);
});

