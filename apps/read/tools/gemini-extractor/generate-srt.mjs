#!/usr/bin/env node
/**
 * SRT CAPTION GENERATOR
 * Generates SubRip (.srt) captions from OpenStoryManifest
 */

import { readFileSync, writeFileSync } from 'fs';
import { join } from 'path';

const OUTPUT_DIR = './COMPLETE-PACKAGE-FINAL';

console.log('📝 Generating SRT captions...\n');

// Load OpenStoryManifest
const manifestPath = join(OUTPUT_DIR, 'openstory-manifest.json');
let manifest;

try {
  manifest = JSON.parse(readFileSync(manifestPath, 'utf-8'));
  console.log(`✅ Loaded: ${manifestPath}`);
  console.log(`   Title: "${manifest.title}"`);
  console.log(`   Slides: ${manifest.slides.length}`);
} catch (err) {
  console.error(`❌ Error: ${err.message}`);
  console.error('\n⚠️  Run convert-to-openstory.mjs first!');
  process.exit(1);
}

// Generate SRT content
function formatTime(seconds) {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);
  const ms = Math.floor((seconds % 1) * 1000);
  
  return `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}:${String(secs).padStart(2, '0')},${String(ms).padStart(3, '0')}`;
}

const srtEntries = [];
let currentTime = 0;

manifest.slides.forEach((slide, index) => {
  const duration = slide.audioDuration || 4.0;
  const startTime = currentTime;
  const endTime = currentTime + duration;
  
  const caption = slide.caption || `[Page ${index + 1}]`;
  
  srtEntries.push({
    index: index + 1,
    start: formatTime(startTime),
    end: formatTime(endTime),
    text: caption
  });
  
  currentTime = endTime;
});

// Format SRT
const srtContent = srtEntries.map(entry => 
  `${entry.index}\n${entry.start} --> ${entry.end}\n${entry.text}\n`
).join('\n');

// Save SRT
const srtPath = join(OUTPUT_DIR, 'captions.srt');
writeFileSync(srtPath, srtContent);

console.log(`\n✅ Created: ${srtPath}`);
console.log(`✅ Entries: ${srtEntries.length}`);
console.log(`✅ Total duration: ${formatTime(currentTime)}`);
console.log(`✅ Captions with text: ${srtEntries.filter(e => !e.text.startsWith('[')).length}/${srtEntries.length}`);

// Preview first 3 entries
console.log('\n📋 Preview (first 3 entries):');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log(srtEntries.slice(0, 3).map(e => 
  `${e.index}\n${e.start} --> ${e.end}\n${e.text.substring(0, 50)}${e.text.length > 50 ? '...' : ''}`
).join('\n\n'));
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');

console.log('\n✅ SRT GENERATION COMPLETE\n');

