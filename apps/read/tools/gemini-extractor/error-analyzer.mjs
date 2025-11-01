#!/usr/bin/env node
/**
 * ERROR ANALYZER
 * Analyzes test failures and identifies patterns
 */

import fs from 'fs';

const RESULTS_FILE = './test-results.jsonl';

console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log('🔍 ERROR PATTERN ANALYSIS');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

if (!fs.existsSync(RESULTS_FILE)) {
  console.log('❌ No test results found');
  console.log('Run tests first: node test-suite.mjs\n');
  process.exit(0);
}

const results = fs.readFileSync(RESULTS_FILE, 'utf-8')
  .split('\n')
  .filter(line => line.trim())
  .map(line => JSON.parse(line));

const failures = results.filter(r => !r.success || r.images === 0 || r.audio === 0);
const total = results.length;

console.log(`Total Tests: ${total}`);
console.log(`Failures: ${failures.length}\n`);

if (failures.length === 0) {
  console.log('✅ NO FAILURES - All tests successful!\n');
  process.exit(0);
}

// Analyze failure patterns
console.log('FAILURE PATTERNS:');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

// Pattern 1: URL format
const urlFormats = {};
failures.forEach(f => {
  const format = f.url.includes('/share/') ? '/share/' : 
                 f.url.includes('/gem/storybook/') ? '/gem/storybook/' : 'other';
  urlFormats[format] = (urlFormats[format] || 0) + 1;
});

console.log('1. URL Format Distribution:');
Object.entries(urlFormats).forEach(([format, count]) => {
  console.log(`   ${format}: ${count} failures`);
});
console.log('');

// Pattern 2: Error types
const errorTypes = {};
failures.forEach(f => {
  const errorKey = f.error || 'Unknown';
  errorTypes[errorKey] = (errorTypes[errorKey] || 0) + 1;
});

console.log('2. Error Type Distribution:');
Object.entries(errorTypes).sort((a, b) => b[1] - a[1]).forEach(([error, count]) => {
  console.log(`   "${error}": ${count} occurrences`);
});
console.log('');

// Pattern 3: Asset capture failures
const assetIssues = failures.filter(f => f.success && (f.images === 0 || f.audio === 0));
console.log(`3. Asset Capture Issues: ${assetIssues.length}`);
if (assetIssues.length > 0) {
  assetIssues.forEach(f => {
    console.log(`   ${f.id}: Images=${f.images}, Audio=${f.audio}`);
  });
}
console.log('');

// Pattern 4: Text extraction
const textIssues = results.filter(r => r.text === 0 || r.text === r.images);
console.log(`4. Text Extraction Analysis: ${textIssues.length} with issues`);
console.log(`   Note: Text limitation is expected (Gemini architecture)\n`);

// Recommendations
console.log('RECOMMENDATIONS:');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

if (urlFormats['/gem/storybook/'] > 0) {
  console.log(`⚠️  ${urlFormats['/gem/storybook/']} /gem/storybook/ URLs failed (expected)`);
  console.log('   → Remove /gem/storybook/ URLs, use /share/ only\n');
}

const authErrors = Object.keys(errorTypes).filter(e => e.includes('auth') || e.includes('Sign in')).length;
if (authErrors > 0) {
  console.log('🚨 Authentication errors detected');
  console.log('   → Verify URLs are publicly shared\n');
}

if (assetIssues.length > 3) {
  console.log('⚠️  Multiple asset capture failures');
  console.log('   → Check network conditions');
  console.log('   → Increase wait times?\n');
}

console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

