#!/usr/bin/env tsx
/**
 * Phase 1 Validation: Test render service with real measurements
 * Generates empirical data for P2 gate thresholds
 */

import { promises as fs } from 'fs';
import * as path from 'path';

const RENDER_SERVICE_URL = process.env.RENDER_SERVICE_URL || 'http://localhost:8080/render';

interface RenderResult {
  slideCount: number;
  renderTimeS: number;
  success: boolean;
  timestamp: string;
}

async function runValidation() {
  console.log('🔬 Phase 1 Validation: Render Service Testing\n');
  
  const results: RenderResult[] = [];
  const testCases = [3, 5, 10, 13];
  
  for (const slideCount of testCases) {
    console.log(`\n📊 Testing ${slideCount} slides (n=3 runs)...`);
    
    for (let run = 1; run <= 3; run++) {
      const manifest = generateManifest(slideCount);
      const startTime = Date.now();
      
      try {
        const response = await fetch(RENDER_SERVICE_URL, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ manifest })
        });
        
        const renderTimeS = (Date.now() - startTime) / 1000;
        const data = await response.json();
        
        if (response.ok) {
          console.log(`   Run ${run}: ✅ ${renderTimeS.toFixed(2)}s`);
          results.push({
            slideCount,
            renderTimeS,
            success: true,
            timestamp: new Date().toISOString()
          });
        } else {
          console.log(`   Run ${run}: ❌ ${data.error}`);
          results.push({
            slideCount,
            renderTimeS,
            success: false,
            timestamp: new Date().toISOString()
          });
        }
      } catch (err: any) {
        console.log(`   Run ${run}: ❌ ${err.message}`);
      }
      
      await new Promise(r => setTimeout(r, 1000)); // Brief pause
    }
  }
  
  // Analysis
  console.log('\n\n📈 Empirical Analysis:\n');
  
  for (const slideCount of testCases) {
    const runs = results.filter(r => r.slideCount === slideCount && r.success);
    if (runs.length === 0) continue;
    
    const times = runs.map(r => r.renderTimeS);
    const mean = times.reduce((a, b) => a + b, 0) / times.length;
    const variance = times.reduce((a, b) => a + Math.pow(b - mean, 2), 0) / times.length;
    const stdDev = Math.sqrt(variance);
    const p95 = mean + 1.645 * stdDev; // 95th percentile (1-tail)
    
    console.log(`${slideCount} slides:`);
    console.log(`  Mean: ${mean.toFixed(2)}s`);
    console.log(`  Std Dev: ${stdDev.toFixed(2)}s`);
    console.log(`  P95: ${p95.toFixed(2)}s`);
    console.log(`  Time/slide: ${(mean / slideCount).toFixed(2)}s\n`);
  }
  
  // Calculate recommended P2 threshold
  const allSuccessful = results.filter(r => r.success);
  if (allSuccessful.length > 0) {
    const timePerSlide = allSuccessful.map(r => r.renderTimeS / r.slideCount);
    const avgTimePerSlide = timePerSlide.reduce((a, b) => a + b, 0) / timePerSlide.length;
    const recommended = (slides: number) => slides * avgTimePerSlide * 1.5 + 15; // 50% buffer + 15s overhead
    
    console.log('💡 Recommended P2 Gate Formula:');
    console.log(`   threshold = slides × ${avgTimePerSlide.toFixed(2)} × 1.5 + 15\n`);
    console.log('   Examples:');
    console.log(`     13 slides: ${recommended(13).toFixed(0)}s`);
    console.log(`     20 slides: ${recommended(20).toFixed(0)}s\n`);
  }
  
  // Save results
  await fs.mkdir('/Users/nguythe/DevAge/outcome_locks', { recursive: true });
  await fs.writeFile(
    '/Users/nguythe/DevAge/outcome_locks/render_validation_results.json',
    JSON.stringify({
      timestamp: new Date().toISOString(),
      results,
      summary: {
        totalRuns: results.length,
        successful: results.filter(r => r.success).length,
        failed: results.filter(r => !r.success).length
      }
    }, null, 2)
  );
  
  console.log('💾 Results saved to: outcome_locks/render_validation_results.json\n');
  
  return results;
}

function generateManifest(slideCount: number) {
  const slides = Array.from({ length: slideCount }, (_, i) => ({
    image: `data:image/svg+xml;base64,${Buffer.from(`<svg width="1920" height="1080" xmlns="http://www.w3.org/2000/svg"><rect width="1920" height="1080" fill="#3498db"/><text x="960" y="540" font-size="100" fill="white" text-anchor="middle" dominant-baseline="middle">Slide ${i+1}</text></svg>`).toString('base64')}`,
    audio: `data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=`,
    transcript: `Test slide ${i+1}`
  }));

  return {
    version: "1.0",
    title: `Validation Test (${slideCount} slides)`,
    image: slides.map(s => s.image),
    audio: slides.map(s => s.audio),
    transcript: slides.map(s => s.transcript)
  };
}

runValidation().catch(err => {
  console.error('❌ Validation failed:', err);
  process.exit(1);
});

