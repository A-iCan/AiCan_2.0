#!/usr/bin/env node
/**
 * CONVERT PLAYWRIGHT OUTPUT TO OPENSTORYMANIFEST
 * Converts extracted data to OpenStoryManifest v2.5.1 format
 */

import { readFileSync, writeFileSync, readdirSync } from 'fs';
import { join } from 'path';

const OUTPUT_DIR = './COMPLETE-PACKAGE-FINAL';

console.log('🔄 Converting to OpenStoryManifest v2.5.1...\n');

// Load existing manifest
const manifestPath = join(OUTPUT_DIR, 'manifest.json');
let manifest;

try {
  manifest = JSON.parse(readFileSync(manifestPath, 'utf-8'));
  console.log(`✅ Loaded: ${manifestPath}`);
} catch (err) {
  console.error(`❌ Error loading manifest: ${err.message}`);
  process.exit(1);
}

// Detect language from index.html
let detectedLanguage = 'en';
let extractedText = [];

try {
  const indexPath = join(OUTPUT_DIR, 'index.html');
  const html = readFileSync(indexPath, 'utf-8');
  
  // Extract text from story data
  const storyMatch = html.match(/const story = ({[\s\S]*?});/);
  if (storyMatch) {
    const storyData = eval('(' + storyMatch[1] + ')');
    extractedText = storyData.pages || [];
    
    // Detect language from first page
    if (extractedText.length > 0) {
      const firstText = extractedText[0].text || '';
      detectedLanguage = detectLanguage(firstText);
      console.log(`✅ Detected language: ${detectedLanguage}`);
      console.log(`✅ Extracted ${extractedText.length} text entries`);
    }
  }
} catch (err) {
  console.log(`⚠️  Could not extract text from index.html: ${err.message}`);
}

// Simple language detection
function detectLanguage(text) {
  const patterns = {
    fr: /\b(le|la|les|un|une|des|de|et|est|dans|sur|pour|avec|par)\b/gi,
    es: /\b(el|la|los|las|un|una|de|y|en|es|por|para|con)\b/gi,
    de: /\b(der|die|das|ein|eine|und|ist|in|mit|von|zu)\b/gi
  };
  
  const frMatch = (text.match(patterns.fr) || []).length;
  const esMatch = (text.match(patterns.es) || []).length;
  const deMatch = (text.match(patterns.de) || []).length;
  
  if (frMatch > 5) return 'fr';
  if (esMatch > 5) return 'es';
  if (deMatch > 5) return 'de';
  return 'en';
}

// Count assets
const assetsDir = join(OUTPUT_DIR, 'assets');
let images = [];
let audio = [];

try {
  const files = readdirSync(assetsDir);
  images = files.filter(f => f.startsWith('image_')).sort();
  audio = files.filter(f => f.startsWith('audio_')).sort();
  
  console.log(`✅ Found ${images.length} images`);
  console.log(`✅ Found ${audio.length} audio files`);
} catch (err) {
  console.error(`❌ Error reading assets: ${err.message}`);
}

// Build OpenStoryManifest v2.5.1
const openStoryManifest = {
  title: manifest.title || 'Gemini Storybook',
  author: '[A]iCan Read',
  createdAt: manifest.extractedAt,
  language: detectedLanguage,
  slides: [],
  meta: {
    sourceUrl: manifest.sourceUrl,
    extractedAt: manifest.extractedAt,
    extractorVersion: '2.5.1-playwright',
    totalAssets: images.length + audio.length,
    uniqueAssets: images.length + audio.length,
    dedupedAssets: 0,
    audioLanguages: [detectedLanguage],
    consistencyScore: 1.0,
    textExtractionEnabled: extractedText.length > 0,
    dynamicWaitEnabled: false,
    extractionMethod: 'playwright'
  }
};

// Build slides
const slideCount = Math.max(images.length, audio.length);

for (let i = 0; i < slideCount; i++) {
  const pageNum = i + 1;
  const textData = extractedText[i] || { text: '' };
  
  openStoryManifest.slides.push({
    id: String(pageNum),
    title: `Page ${pageNum}`,
    caption: textData.text || '',
    captionLanguage: detectedLanguage,
    captionConfidence: textData.text ? 0.85 : 0,
    image: images[i] ? `assets/${images[i]}` : null,
    audio: audio[i] ? `assets/${audio[i]}` : null,
    audioDuration: 4.0, // Default (Playwright doesn't detect duration yet)
    durationSec: 4.0 // Backward compatibility
  });
}

// Save OpenStoryManifest
const openStoryPath = join(OUTPUT_DIR, 'openstory-manifest.json');
writeFileSync(openStoryPath, JSON.stringify(openStoryManifest, null, 2));

console.log(`\n✅ Created: ${openStoryPath}`);
console.log(`✅ Title: "${openStoryManifest.title}"`);
console.log(`✅ Language: ${openStoryManifest.language}`);
console.log(`✅ Slides: ${openStoryManifest.slides.length}`);
console.log(`✅ Text extracted: ${openStoryManifest.slides.filter(s => s.caption).length}/${openStoryManifest.slides.length}`);

console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log('✅ CONVERSION COMPLETE');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

