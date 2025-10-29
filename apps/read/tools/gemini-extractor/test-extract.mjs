#!/usr/bin/env node
// Quick CLI test for extractor

const url = process.argv[2];
if (!url) {
  console.log('Usage: node test-extract.mjs <URL>');
  console.log('\nExample:');
  console.log('  node test-extract.mjs https://example.com/storybook');
  process.exit(1);
}

console.log('🔍 Testing extraction...');
console.log('URL:', url);
console.log('');

const testPayload = {
  url: url,
  waitUntil: 'networkidle',
  timeoutMs: 60000,
  zip: false
};

fetch('http://localhost:8787/api/extract', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(testPayload)
})
.then(res => {
  console.log('Response status:', res.status);
  if (!res.ok) {
    return res.text().then(text => {
      throw new Error(`API Error ${res.status}: ${text}`);
    });
  }
  return res.json();
})
.then(data => {
  console.log('\n✅ EXTRACTION COMPLETE\n');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('📊 RESULTS:');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('');
  console.log('Source URL:', data.metadata.sourceUrl);
  console.log('Fetched at:', data.metadata.fetchedAt);
  console.log('Total assets captured:', data.metadata.assetCount);
  console.log('');
  
  // Analyze asset types
  const imageAssets = data.assets.filter(a => a.contentType.startsWith('image/'));
  const audioAssets = data.assets.filter(a => a.contentType.startsWith('audio/'));
  const cssAssets = data.assets.filter(a => a.contentType.includes('css'));
  const otherAssets = data.assets.filter(a => 
    !a.contentType.startsWith('image/') && 
    !a.contentType.startsWith('audio/') && 
    !a.contentType.includes('css')
  );
  
  console.log('Asset Breakdown:');
  console.log('  🖼️  Images:', imageAssets.length);
  console.log('  🔊 Audio:', audioAssets.length);
  console.log('  🎨 CSS:', cssAssets.length);
  console.log('  📦 Other:', otherAssets.length);
  console.log('');
  
  // Show first few assets
  if (imageAssets.length > 0) {
    console.log('Sample Images:');
    imageAssets.slice(0, 3).forEach((a, i) => {
      console.log(`  ${i+1}. ${a.localPath} (${Math.round(a.bytes/1024)}KB)`);
    });
    console.log('');
  }
  
  if (audioAssets.length > 0) {
    console.log('Sample Audio:');
    audioAssets.slice(0, 3).forEach((a, i) => {
      console.log(`  ${i+1}. ${a.localPath} (${Math.round(a.bytes/1024)}KB)`);
    });
    console.log('');
  }
  
  // Check for story data
  if (data.storyCandidate) {
    console.log('✅ Story data detected!');
    console.log('Keys found:', Object.keys(data.storyCandidate).join(', '));
  } else if (data.jsonBlocks && data.jsonBlocks.length > 0) {
    console.log('⚠️  JSON blocks found but no story candidate detected');
    console.log('JSON blocks:', data.jsonBlocks.length);
  } else {
    console.log('❌ No structured story data found');
  }
  
  console.log('');
  console.log('HTML size:', Math.round(data.html.length / 1024), 'KB');
  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  
  // Write results to file
  const fs = require('fs');
  const timestamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
  const filename = `extraction-result-${timestamp}.json`;
  fs.writeFileSync(filename, JSON.stringify(data, null, 2));
  console.log(`\n📁 Full results saved to: ${filename}`);
  console.log('');
  
  // Summary verdict
  console.log('🎯 VERDICT:');
  if (imageAssets.length > 0 || audioAssets.length > 0) {
    console.log('✅ EXTRACTOR WORKS - Captured media assets!');
  } else {
    console.log('⚠️  NO MEDIA CAPTURED - Page may use client-side generation');
  }
})
.catch(err => {
  console.error('\n❌ EXTRACTION FAILED\n');
  console.error('Error:', err.message);
  process.exit(1);
});
