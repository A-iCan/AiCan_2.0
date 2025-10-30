#!/usr/bin/env node
/**
 * PROGRESS DASHBOARD
 * Real-time tracking of statistical testing progress
 */

import fs from 'fs';

const RESULTS_FILE = './test-results.jsonl';
const TARGET = 73;
const SUCCESS_TARGET = 95.0;

console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log('📊 STATISTICAL TESTING PROGRESS DASHBOARD');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

// Read results
let results = [];
if (fs.existsSync(RESULTS_FILE)) {
  results = fs.readFileSync(RESULTS_FILE, 'utf-8')
    .split('\n')
    .filter(line => line.trim())
    .map(line => JSON.parse(line));
}

const tested = results.length;
const successful = results.filter(r => r.success).length;
const failed = results.filter(r => !r.success).length;
const successRate = tested > 0 ? (successful / tested * 100).toFixed(1) : 0;

// Progress
const progress = (tested / TARGET * 100).toFixed(1);
const remaining = TARGET - tested;

console.log('OVERALL PROGRESS:');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

console.log(`Tests Completed: ${tested}/${TARGET} (${progress}%)`);
console.log(`Success Rate: ${successRate}% (target: ≥${SUCCESS_TARGET}%)`);
console.log(`Successful: ${successful}`);
console.log(`Failed: ${failed}`);
console.log(`Remaining: ${remaining}\n`);

// Progress bar
const barLength = 50;
const filled = Math.round((tested / TARGET) * barLength);
const bar = '█'.repeat(filled) + '░'.repeat(barLength - filled);
console.log(`[${bar}] ${progress}%\n`);

// Target status
if (tested >= TARGET) {
  if (parseFloat(successRate) >= SUCCESS_TARGET) {
    console.log('✅ TARGET ACHIEVED!');
    console.log(`   ${tested} tests, ${successRate}% success`);
    console.log('   ✅ Automation APPROVED\n');
  } else {
    console.log('⚠️  TARGET NOT MET');
    console.log(`   Success rate ${successRate}% < ${SUCCESS_TARGET}%`);
    console.log('   ❌ Automation NOT approved\n');
  }
} else {
  console.log(`⏳ IN PROGRESS: Need ${remaining} more tests\n`);
}

// Breakdown by success/failure
if (tested > 0) {
  console.log('RESULTS BREAKDOWN:');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  
  // Success details
  if (successful > 0) {
    const avgImages = results.filter(r => r.success).reduce((sum, r) => sum + r.images, 0) / successful;
    const avgAudio = results.filter(r => r.success).reduce((sum, r) => sum + r.audio, 0) / successful;
    const avgText = results.filter(r => r.success).reduce((sum, r) => sum + r.text, 0) / successful;
    
    console.log(`Successful Extractions (${successful}):`);
    console.log(`  Average Images: ${avgImages.toFixed(1)}`);
    console.log(`  Average Audio: ${avgAudio.toFixed(1)}`);
    console.log(`  Average Text Pages: ${avgText.toFixed(1)}\n`);
  }
  
  // Failures
  if (failed > 0) {
    console.log(`Failed Extractions (${failed}):`);
    results.filter(r => !r.success).forEach((r, idx) => {
      console.log(`  ${idx + 1}. ${r.id}: ${r.error || 'Unknown error'}`);
    });
    console.log('');
  }
}

// Next milestone
if (tested < TARGET) {
  const nextMilestone = tested < 20 ? 20 : (tested < 50 ? 50 : TARGET);
  const toMilestone = nextMilestone - tested;
  console.log('NEXT MILESTONE:');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  console.log(`${toMilestone} more tests to reach ${nextMilestone}/${TARGET}\n`);
}

// Time estimate
if (tested > 0 && tested < TARGET) {
  const avgDuration = results.reduce((sum, r) => sum + (r.duration || 120000), 0) / results.length / 1000;
  const remainingTime = (remaining * avgDuration) / 60;
  console.log('TIME ESTIMATE:');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  console.log(`Average test time: ${avgDuration.toFixed(0)}s`);
  console.log(`Estimated remaining: ${remainingTime.toFixed(0)} minutes\n`);
}

console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log('📝 To continue:');
console.log('   1. Add URLs to test-suite.mjs');
console.log('   2. Run: node test-suite.mjs');
console.log('   3. Check progress: node progress-dashboard.mjs');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

// Save summary
const summary = {
  timestamp: new Date().toISOString(),
  tested,
  successful,
  failed,
  successRate: parseFloat(successRate),
  progress: parseFloat(progress),
  remaining,
  targetMet: tested >= TARGET && parseFloat(successRate) >= SUCCESS_TARGET
};

fs.writeFileSync('./progress-summary.json', JSON.stringify(summary, null, 2));
console.log('💾 Progress saved to: progress-summary.json\n');

