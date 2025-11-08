#!/usr/bin/env node
/**
 * MANIFEST LOADING TEST
 * Validates that manifest.json will load correctly in Chrome
 */

import { readFileSync } from 'fs';

console.log('\n🧪 TEST: Manifest.json Chrome Compatibility\n');

let manifest;
try {
  manifest = JSON.parse(readFileSync('./manifest.json', 'utf-8'));
  console.log('✅ Valid JSON');
} catch (err) {
  console.error('❌ Invalid JSON:', err.message);
  process.exit(1);
}

// Check Manifest V3 requirements
const errors = [];
const warnings = [];

// Required fields
if (manifest.manifest_version !== 3) {
  errors.push('Must be Manifest V3');
}

if (!manifest.name) errors.push('Missing name');
if (!manifest.version) errors.push('Missing version');
if (!manifest.action) warnings.push('No action defined');
if (!manifest.background) errors.push('Missing background');
if (!manifest.permissions) warnings.push('No permissions');

// Check content_scripts loading order
if (manifest.content_scripts?.[0]?.js) {
  const scripts = manifest.content_scripts[0].js;
  console.log(`\n📋 Content Scripts Load Order:`);
  scripts.forEach((script, i) => {
    console.log(`   ${i+1}. ${script}`);
  });
  
  // TextExtractor and DynamicWait should load BEFORE content.js
  const textExtractorIndex = scripts.indexOf('src/textExtractor.js');
  const dynamicWaitIndex = scripts.indexOf('src/dynamicWait.js');
  const contentIndex = scripts.indexOf('content.js');
  
  if (textExtractorIndex >= 0 && textExtractorIndex < contentIndex) {
    console.log('✅ textExtractor.js loads before content.js');
  } else if (textExtractorIndex >= 0) {
    errors.push('textExtractor.js must load BEFORE content.js');
  }
  
  if (dynamicWaitIndex >= 0 && dynamicWaitIndex < contentIndex) {
    console.log('✅ dynamicWait.js loads before content.js');
  } else if (dynamicWaitIndex >= 0) {
    errors.push('dynamicWait.js must load BEFORE content.js');
  }
}

// Summary
console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log(`❌ Errors: ${errors.length}`);
errors.forEach(e => console.log(`   - ${e}`));

console.log(`\n⚠️  Warnings: ${warnings.length}`);
warnings.forEach(w => console.log(`   - ${w}`));

if (errors.length === 0) {
  console.log('\n✅ MANIFEST IS CHROME-COMPATIBLE');
  process.exit(0);
} else {
  console.log('\n❌ MANIFEST HAS ERRORS');
  process.exit(1);
}

