#!/usr/bin/env node
import fs from 'fs';

console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log('📊 STATISTICAL ANALYSIS (n=2)');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

// Read test results
const results = fs.readFileSync('test-results.jsonl', 'utf-8')
  .split('\n')
  .filter(line => line.trim())
  .map(line => JSON.parse(line));

console.log(`Sample Size: n=${results.length}\n`);

// Calculate success metrics
const completed = results.filter(r => r.success);
const fullSuccess = results.filter(r => r.images > 0 && r.audio > 0);
const partialSuccess = results.filter(r => r.success && (r.images === 0 || r.audio === 0));
const failed = results.filter(r => !r.success);

console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log('COMPLETION RATES:');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

console.log(`Completed: ${completed.length}/${results.length} (${(completed.length/results.length*100).toFixed(1)}%)`);
console.log(`Full Success: ${fullSuccess.length}/${results.length} (${(fullSuccess.length/results.length*100).toFixed(1)}%)`);
console.log(`Partial Success: ${partialSuccess.length}/${results.length} (${(partialSuccess.length/results.length*100).toFixed(1)}%)`);
console.log(`Failed: ${failed.length}/${results.length} (${(failed.length/results.length*100).toFixed(1)}%)\n`);

// Calculate averages for successful extractions
if (fullSuccess.length > 0) {
  const avgImages = fullSuccess.reduce((sum, r) => sum + r.images, 0) / fullSuccess.length;
  const avgAudio = fullSuccess.reduce((sum, r) => sum + r.audio, 0) / fullSuccess.length;
  const avgText = fullSuccess.reduce((sum, r) => sum + r.text, 0) / fullSuccess.length;
  const avgDuration = fullSuccess.reduce((sum, r) => sum + r.duration, 0) / fullSuccess.length;

  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('EXTRACTION QUALITY (Full Success Only):');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  
  console.log(`Average Images: ${avgImages.toFixed(1)}`);
  console.log(`Average Audio: ${avgAudio.toFixed(1)}`);
  console.log(`Average Text: ${avgText.toFixed(1)}`);
  console.log(`Average Duration: ${(avgDuration/1000).toFixed(1)}s\n`);
}

// Statistical limitations
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log('⚠️  STATISTICAL LIMITATIONS:');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

console.log(`Sample size: n=${results.length} (need n≥30 for validity)`);
console.log('Confidence intervals: CANNOT CALCULATE (insufficient n)');
console.log('Statistical significance: CANNOT DETERMINE');
console.log('Variance/SD: NOT MEANINGFUL with n=2\n');

console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log('HONEST ASSESSMENT:');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

console.log('WHAT WE CAN CLAIM:');
console.log('✅ "Tool completed 2/2 extractions (100% completion)"');
console.log('✅ "1/2 had full asset capture (50%)"');
console.log('✅ "1/2 had text-only capture (50%)"');
console.log('✅ "Average duration: ~114 seconds"\n');

console.log('WHAT WE CANNOT CLAIM:');
console.log('❌ "Reliable" (n=2, not statistically valid)');
console.log('❌ "Success rate with confidence" (need n≥30)');
console.log('❌ "Production ready" (insufficient testing)');
console.log('❌ Any statistical significance\n');

console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
console.log('CLASSIFICATION:');
console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

console.log('Status: PROOF OF CONCEPT');
console.log('Evidence: Demonstrated capability (n=2)');
console.log('Validation: INCOMPLETE (n=2, not n≥30)');
console.log('Recommendation: Document as "proof of concept, limited testing"\n');

console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

