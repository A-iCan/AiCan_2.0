const fetch = (...args) => import('node-fetch').then(({default: fetch}) => fetch(...args));

const url = "https://gemini.google.com/share/b3c73940a8ed";

console.log('🔍 Testing Gemini share link...');
console.log('URL:', url);
console.log('');

// Try with more lenient settings
const testPayload = {
  url: url,
  waitUntil: 'load', // Less strict than 'networkidle'
  timeoutMs: 90000,  // 90 seconds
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
      console.error('❌ Error:', text);
      throw new Error(`API Error ${res.status}`);
    });
  }
  return res.json();
})
.then(data => {
  console.log('\n✅ EXTRACTION COMPLETE\n');
  console.log('Assets captured:', data.metadata.assetCount);
  
  const images = data.assets.filter(a => a.contentType.startsWith('image/'));
  const audio = data.assets.filter(a => a.contentType.startsWith('audio/'));
  
  console.log('Images:', images.length);
  console.log('Audio:', audio.length);
  console.log('');
  
  if (data.storyCandidate) {
    console.log('✅ Story data found!');
    console.log(JSON.stringify(data.storyCandidate, null, 2).slice(0, 500));
  }
  
  // Save results
  const fs = require('fs');
  fs.writeFileSync('gemini-extraction.json', JSON.stringify(data, null, 2));
  console.log('\n📁 Saved to: gemini-extraction.json');
})
.catch(err => {
  console.error('\n❌ Failed:', err.message);
  process.exit(1);
});
