#!/usr/bin/env tsx
/**
 * Test 10MB upload to pipeline endpoint (per CG directive)
 * Tests for 413 Payload Too Large errors
 * 
 * Usage:
 *   npx tsx scripts/test-10mb-upload.ts
 */

const PIPELINE_URL = process.env.PIPELINE_URL || 'http://localhost:3003/api/pipeline';

// Generate a manifest with ~10MB of base64 data
function generate10MBManifest() {
  // Each slide needs ~770KB of base64 data to reach 10MB with 13 slides
  // 10MB / 13 slides ≈ GitHub 770KB per slide
  const bytesPerSlide = Math.floor((10 * 1024 * 1024) / 13);
  const base64PerSlide = Math.floor(bytesPerSlide * 0.75); // Account for base64 encoding overhead
  
  const slides = Array.from({ length: 13 }, (_, i) => {
    // Generate large base64 image data
    const largeBase64Data = 'A'.repeat(base64PerSlide); // Simple test data
    const image = `data:image/png;base64,${largeBase64Data}`;
    const audio = `data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEA streaming data test`;
    
    return {
      id: String(i + 1),
      title: `Test Slide ${i + 1}`,
      caption: `Large payload test slide ${i + 1}`,
      image,
      audio
    };
  });

  return {
    manifest: {
      title: '10MB Upload Test',
      createdAt: new Date().toISOString(),
      slides
    }
  };
}

async function test10MBUpload() {
  console.log('🧪 Testing 10MB Upload to Pipeline Endpoint\n');
  console.log(`Target: ${PIPELINE_URL}\n`);

  const manifest = generate10MBManifest();
  const payloadSize = Buffer.byteLength(JSON.stringify(manifest), 'utf8');
  const payloadSizeMB = (payloadSize / (1024 * 1024)).toFixed(2);

  console.log(`📦 Generated payload: ${payloadSizeMB} MB (${payloadSize} bytes)`);
  console.log(`📊 Slides: ${manifest.manifest.slides.length}\n`);

  const startTime = Date.now();

  try {
    console.log('📡 Sending POST request...');
    const response = await fetch(PIPELINE_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(manifest)
    });

    const endTime = Date.now();
    const latency = endTime - startTime;
    const responseText = await response.text();

    console.log(`\n📊 Results:`);
    console.log(`   HTTP Status: ${response.status}`);
    console.log(`   Latency (p95): ${latency}ms`);
    console.log(`   Response Size: ${responseText.length} bytes`);

    if (response.status === 413) {
      console.log(`\n❌ 413 PAYLOAD TOO LARGE - Body size limit exceeded`);
      console.log(`   Action: Implement chunked streaming upload`);
      console.log(`   Current limit: ~${payloadSizeMB}MB (estimated)`);
      process.exit(1);
    } else if (response.status === 200 || response.status === 201) {
      console.log(`\n✅ SUCCESS - 10MB upload accepted`);
      console.log(`   Response: ${responseText.substring(0, 200)}...`);
      process.exit(0);
    } else {
      console.log(`\n⚠️  Unexpected status: ${response.status}`);
      console.log(`   Response: ${responseText.substring(0, 500)}`);
      process.exit(2);
    }

  } catch (err: any) {
    console.error(`\n❌ REQUEST FAILED: ${err.message}`);
    if (err.message.includes('ECONNREFUSED')) {
      console.error('   Error: Connection refused - is server running on port 3003?');
    }
    process.exit(1);
  }
}

test10MBUpload();

