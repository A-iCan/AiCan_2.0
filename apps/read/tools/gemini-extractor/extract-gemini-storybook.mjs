#!/usr/bin/env node
import { extractBundle } from './server/extractor.mjs';
import fs from 'fs';

const url = "https://gemini.google.com/share/b3c73940a8ed";

console.log('🎯 EXTRACTING GEMINI STORYBOOK');
console.log('URL:', url);
console.log('');
console.log('⏳ Starting extraction (this may take 90+ seconds)...');
console.log('');

try {
  const bundle = await extractBundle({
    url: url,
    waitUntil: 'load', // Don't wait for networkidle (Gemini keeps polling)
    timeoutMs: 120000, // 2 minutes
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
  });

  console.log('✅ EXTRACTION COMPLETE!\n');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('📊 RESULTS:');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  
  console.log('Fetched at:', bundle.metadata.fetchedAt);
  console.log('Total assets:', bundle.metadata.assetCount);
  console.log('');
  
  // Analyze assets
  const images = bundle.assets.filter(a => a.contentType.startsWith('image/'));
  const audio = bundle.assets.filter(a => a.contentType.startsWith('audio/'));
  const css = bundle.assets.filter(a => a.contentType.includes('css'));
  const fonts = bundle.assets.filter(a => a.contentType.includes('font'));
  const other = bundle.assets.filter(a => 
    !a.contentType.startsWith('image/') && 
    !a.contentType.startsWith('audio/') && 
    !a.contentType.includes('css') &&
    !a.contentType.includes('font')
  );
  
  console.log('🎨 Asset Breakdown:');
  console.log('  Images:', images.length);
  console.log('  Audio:', audio.length);
  console.log('  CSS:', css.length);
  console.log('  Fonts:', fonts.length);
  console.log('  Other:', other.length);
  console.log('');
  
  // Show details
  if (images.length > 0) {
    console.log('🖼️  IMAGES CAPTURED:');
    images.forEach((a, i) => {
      console.log(`  ${i+1}. ${Math.round(a.bytes/1024)}KB - ${a.contentType}`);
      console.log(`     ${a.originalUrl.slice(0, 80)}...`);
    });
    console.log('');
  } else {
    console.log('⚠️  NO IMAGES captured (may be inline/canvas)');
    console.log('');
  }
  
  if (audio.length > 0) {
    console.log('🔊 AUDIO CAPTURED:');
    audio.forEach((a, i) => {
      console.log(`  ${i+1}. ${Math.round(a.bytes/1024)}KB - ${a.contentType}`);
      console.log(`     ${a.originalUrl.slice(0, 80)}...`);
    });
    console.log('');
  } else {
    console.log('⚠️  NO AUDIO captured (may be inline/WebAudio)');
    console.log('');
  }
  
  // Check for story data
  if (bundle.storyCandidate) {
    console.log('✅ STORY DATA FOUND!');
    console.log(JSON.stringify(bundle.storyCandidate, null, 2).slice(0, 500) + '...');
    console.log('');
  } else if (bundle.jsonBlocks.length > 0) {
    console.log('📝 JSON blocks found:', bundle.jsonBlocks.length);
    console.log('First block preview:');
    console.log(JSON.stringify(bundle.jsonBlocks[0], null, 2).slice(0, 300) + '...');
    console.log('');
  } else {
    console.log('❌ No structured story data found');
    console.log('');
  }
  
  // Save results
  const timestamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
  const filename = `gemini-storybook-extraction-${timestamp}.json`;
  fs.writeFileSync(filename, JSON.stringify(bundle, null, 2));
  
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('💾 SAVED TO:', filename);
  console.log('HTML size:', Math.round(bundle.html.length / 1024), 'KB');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');
  
  // Verdict
  console.log('🎯 VERDICT:');
  if (images.length > 0 || audio.length > 0) {
    console.log('✅ EXTRACTION SUCCESS - Media assets captured!');
    console.log('   You can now download as ZIP from the UI');
  } else {
    console.log('⚠️  NO MEDIA CAPTURED');
    console.log('   Possible reasons:');
    console.log('   - Images/audio are Base64 inline data');
    console.log('   - Content generated client-side (Canvas/WebAudio)');
    console.log('   - Authentication required');
    console.log('   - Content loads after initial render');
  }
  
  process.exit(0);
  
} catch (error) {
  console.error('\n❌ EXTRACTION FAILED\n');
  console.error('Error:', error.message);
  console.error('');
  console.error('Possible issues:');
  console.error('  - Page requires authentication');
  console.error('  - Timeout too short');
  console.error('  - Network issues');
  console.error('  - Page structure incompatible');
  process.exit(1);
}
