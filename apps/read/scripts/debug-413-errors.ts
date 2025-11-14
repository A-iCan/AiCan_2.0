#!/usr/bin/env tsx
/**
 * Debug 413 Payload Too Large Errors
 * 
 * Helps CU2 and CC1 diagnose and fix extension upload issues
 * 
 * Usage:
 *   npx tsx scripts/debug-413-errors.ts
 */

import { promises as fs } from 'fs';
import * as path from 'path';

const ORCHESTRATOR_URL = process.env.ORCHESTRATOR_URL || 'http://localhost:3000/api/pipeline';
const RENDER_SERVICE_URL = process.env.RENDER_SERVICE_URL || 'http://localhost:8080/render';

interface TestResult {
  size: string;
  status: number;
  success: boolean;
  error?: string;
}

async function testPayloadSizes() {
  console.log('🔍 Debugging 413 Payload Too Large Errors\n');
  console.log('Target URLs:');
  console.log('  Orchestrator:', ORCHESTRATOR_URL);
  console.log('  Render Service:', RENDER_SERVICE_URL);
  console.log('');

  const testSizes = [
    { name: '1MB', bytes: 1 * 1024 * 1024 },
    { name: '5MB', bytes: 5 * 1024 * 1024 },
    { name: '10MB', bytes: 10 * 1024 * 1024 },
    { name: '20MB', bytes: 20 * 1024 * 1024 },
    { name: '50MB', bytes: 50 * 1024 * 1024 }
  ];

  const results: TestResult[] = [];

  for (const test of testSizes) {
    console.log(`📦 Testing ${test.name} payload...`);
    
    try {
      const manifest = generateManifestWithSize(test.bytes);
      const payloadSize = new Blob([JSON.stringify({ manifest })]).size;
      
      console.log(`   Actual size: ${(payloadSize / 1024 / 1024).toFixed(2)}MB`);

      const startTime = Date.now();
      const response = await fetch(RENDER_SERVICE_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ manifest })
      });

      const duration = Date.now() - startTime;

      if (response.ok) {
        console.log(`   ✅ SUCCESS (${response.status}) in ${duration}ms`);
        results.push({ size: test.name, status: response.status, success: true });
      } else {
        console.log(`   ❌ FAILED (${response.status}) in ${duration}ms`);
        const error = await response.text();
        results.push({ size: test.name, status: response.status, success: false, error });
        
        if (response.status === 413) {
          console.log(`   💡 Recommendation: Implement chunked upload for payloads > ${(payloadSize / 1024 / 1024).toFixed(0)}MB`);
          break; // Stop testing larger sizes
        }
      }
    } catch (err: any) {
      console.log(`   ❌ ERROR: ${err.message}`);
      results.push({ size: test.name, status: 0, success: false, error: err.message });
    }
    
    console.log('');
  }

  // Summary
  console.log('📊 Test Summary:\n');
  console.table(results);

  // Recommendations
  const maxSuccessful = results.filter(r => r.success).pop();
  const firstFailure = results.find(r => !r.success);

  console.log('\n💡 Recommendations:\n');
  
  if (maxSuccessful) {
    console.log(`✅ Current limit: ~${maxSuccessful.size}`);
  }
  
  if (firstFailure?.status === 413) {
    console.log('❌ 413 Payload Too Large detected');
    console.log('');
    console.log('Solutions:');
    console.log('  1. Increase server body size limit:');
    console.log('     • Express: app.use(express.json({ limit: "50mb" }))');
    console.log('     • Nginx: client_max_body_size 50M;');
    console.log('     • Vercel: No direct control, use chunking');
    console.log('');
    console.log('  2. Implement chunked upload:');
    console.log('     • Split manifest into 10MB chunks');
    console.log('     • Upload chunks sequentially');
    console.log('     • Reassemble on server');
    console.log('');
    console.log('  3. Compress assets:');
    console.log('     • Use WebP instead of PNG (30-50% smaller)');
    console.log('     • Use Opus audio instead of WAV');
    console.log('     • Stream large files to S3/GCS instead of data URLs');
  }

  // Generate chunking example
  if (firstFailure?.status === 413) {
    console.log('\n📝 Example: Chunked Upload Implementation\n');
    console.log('```typescript');
    console.log('// In extension background.js:');
    console.log('async function uploadManifestChunked(manifest) {');
    console.log('  const chunks = chunkify(JSON.stringify(manifest), 10 * 1024 * 1024);');
    console.log('  const uploadId = crypto.randomUUID();');
    console.log('  ');
    console.log('  for (let i = 0; i < chunks.length; i++) {');
    console.log('    await fetch("/api/upload-chunk", {');
    console.log('      method: "POST",');
    console.log('      body: JSON.stringify({');
    console.log('        uploadId,');
    console.log('        chunk: i,');
    console.log('        total: chunks.length,');
    console.log('        data: chunks[i]');
    console.log('      })');
    console.log('    });');
    console.log('  }');
    console.log('  ');
    console.log('  // Trigger final assembly');
    console.log('  return await fetch("/api/assemble", {');
    console.log('    method: "POST",');
    console.log('    body: JSON.stringify({ uploadId })');
    console.log('  });');
    console.log('}');
    console.log('```');
  }

  // Save results
  await fs.mkdir('/Users/nguythe/DevAge/outcome_locks', { recursive: true });
  await fs.writeFile(
    '/Users/nguythe/DevAge/outcome_locks/debug_413_results.json',
    JSON.stringify({ ts: new Date().toISOString(), results }, null, 2)
  );

  console.log('\n📁 Results saved to: outcome_locks/debug_413_results.json\n');
}

function generateManifestWithSize(targetBytes: number) {
  // Generate dummy manifest with target size
  const slideSize = 50 * 1024; // ~50KB per slide
  const numSlides = Math.ceil(targetBytes / slideSize);
  
  const slides = Array.from({ length: numSlides }, (_, i) => ({
    image: `data:image/svg+xml;base64,${Buffer.from('<svg width="1920" height="1080"><rect fill="red"/></svg>').toString('base64')}`,
    audio: "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=",
    transcript: `Slide ${i+1}`
  }));

  return {
    version: "1.0",
    title: `Test ${Math.round(targetBytes / 1024 / 1024)}MB`,
    image: slides.map(s => s.image),
    audio: slides.map(s => s.audio),
    transcript: slides.map(s => s.transcript)
  };
}

testPayloadSizes().catch(err => {
  console.error('Fatal error:', err);
  process.exit(1);
});

