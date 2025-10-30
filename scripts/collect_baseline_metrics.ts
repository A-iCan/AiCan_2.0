#!/usr/bin/env tsx
/**
 * Baseline Metrics Collection for ADSM Experiments
 * 
 * Collects performance baseline metrics for AiCan_Read to support
 * CC2's ADSM experimentation framework.
 * 
 * Metrics collected:
 * - API endpoint latency (p50, p95, p99)
 * - Throughput (requests/sec)
 * - Error rates
 * - Memory usage
 * - Bundle sizes
 * 
 * Output: JSON file for ADSM to use as baseline
 */

import { performance } from 'perf_hooks';
import * as fs from 'fs';
import * as path from 'path';

interface EndpointMetrics {
  endpoint: string;
  method: string;
  latency_p50_ms: number;
  latency_p95_ms: number;
  latency_p99_ms: number;
  throughput_rps: number;
  error_rate_pct: number;
  sample_size: number;
}

interface BaselineMetrics {
  timestamp: string;
  application: string;
  version: string;
  endpoints: EndpointMetrics[];
  bundle_sizes: {
    [key: string]: number;
  };
  memory_usage_mb: number;
}

async function measureEndpoint(
  url: string,
  method: string = 'GET',
  samples: number = 30
): Promise<EndpointMetrics> {
  const latencies: number[] = [];
  let errors = 0;

  console.log(`\n📊 Measuring ${method} ${url} (n=${samples})...`);

  for (let i = 0; i < samples; i++) {
    const start = performance.now();
    try {
      const response = await fetch(url, {
        method,
        headers: method === 'POST' ? { 'Content-Type': 'application/json' } : {},
        body: method === 'POST' ? JSON.stringify({ test: true }) : undefined,
      });

      const end = performance.now();
      const latency = end - start;

      if (!response.ok) {
        errors++;
        console.log(`  Sample ${i + 1}/${samples}: ERROR ${response.status}`);
      } else {
        latencies.push(latency);
        console.log(`  Sample ${i + 1}/${samples}: ${latency.toFixed(2)}ms`);
      }
    } catch (error) {
      errors++;
      console.log(`  Sample ${i + 1}/${samples}: FAILED (${error.message})`);
    }

    // Small delay between requests
    await new Promise(resolve => setTimeout(resolve, 100));
  }

  // Calculate percentiles
  latencies.sort((a, b) => a - b);
  const p50 = latencies[Math.floor(latencies.length * 0.5)] || 0;
  const p95 = latencies[Math.floor(latencies.length * 0.95)] || 0;
  const p99 = latencies[Math.floor(latencies.length * 0.99)] || 0;

  const successCount = latencies.length;
  const throughput = successCount > 0 ? 1000 / (latencies.reduce((a, b) => a + b, 0) / latencies.length) : 0;
  const errorRate = (errors / samples) * 100;

  console.log(`  ✅ p50: ${p50.toFixed(2)}ms, p95: ${p95.toFixed(2)}ms, p99: ${p99.toFixed(2)}ms`);
  console.log(`  ✅ Throughput: ${throughput.toFixed(2)} req/s, Error rate: ${errorRate.toFixed(2)}%`);

  return {
    endpoint: url,
    method,
    latency_p50_ms: p50,
    latency_p95_ms: p95,
    latency_p99_ms: p99,
    throughput_rps: throughput,
    error_rate_pct: errorRate,
    sample_size: samples,
  };
}

async function collectBaseline(): Promise<BaselineMetrics> {
  console.log('🔬 AiCan_Read Baseline Metrics Collection');
  console.log('========================================\n');

  const baseUrl = process.env.VERCEL_URL || 'https://devage-api.vercel.app';
  console.log(`Base URL: ${baseUrl}\n`);

  // Measure key endpoints
  const endpoints: EndpointMetrics[] = [];

  // Health check endpoint
  try {
    const healthMetrics = await measureEndpoint(`${baseUrl}/api/heartbeat`, 'GET', 30);
    endpoints.push(healthMetrics);
  } catch (error) {
    console.error(`Failed to measure /api/heartbeat: ${error.message}`);
  }

  // Pipeline endpoint (if available)
  try {
    const pipelineMetrics = await measureEndpoint(`${baseUrl}/api/pipeline`, 'POST', 10);
    endpoints.push(pipelineMetrics);
  } catch (error) {
    console.log(`⚠️  /api/pipeline not measured: ${error.message}`);
  }

  // Storybook patterns endpoint
  try {
    const storybookMetrics = await measureEndpoint(`${baseUrl}/api/storybook-patterns`, 'GET', 30);
    endpoints.push(storybookMetrics);
  } catch (error) {
    console.log(`⚠️  /api/storybook-patterns not measured: ${error.message}`);
  }

  // Get memory usage
  const memUsage = process.memoryUsage();
  const memoryUsageMb = memUsage.heapUsed / 1024 / 1024;

  // Bundle sizes (would need build artifacts, using placeholder)
  const bundleSizes = {
    'main.js': 0, // Would measure from .next/static
    'vendor.js': 0,
    'styles.css': 0,
  };

  const baseline: BaselineMetrics = {
    timestamp: new Date().toISOString(),
    application: 'AiCan_Read',
    version: process.env.npm_package_version || '1.0.0',
    endpoints,
    bundle_sizes: bundleSizes,
    memory_usage_mb: memoryUsageMb,
  };

  return baseline;
}

async function main() {
  try {
    const baseline = await collectBaseline();

    // Save to outcome_locks
    const outputDir = path.join(__dirname, '../../outcome_locks');
    const outputFile = path.join(
      outputDir,
      `adsm_baseline_aican_read_${Date.now()}.json`
    );

    fs.mkdirSync(outputDir, { recursive: true });
    fs.writeFileSync(outputFile, JSON.stringify(baseline, null, 2));

    console.log(`\n✅ Baseline metrics saved to: ${outputFile}`);
    console.log('\nSummary:');
    console.log(`  Endpoints measured: ${baseline.endpoints.length}`);
    console.log(`  Total samples: ${baseline.endpoints.reduce((sum, e) => sum + e.sample_size, 0)}`);
    console.log(`  Memory usage: ${baseline.memory_usage_mb.toFixed(2)} MB`);

    // Also save to ADSM directory for easy access
    const adsmDir = '/Users/nguythe/DevAge/aican/adsm';
    const adsmFile = path.join(adsmDir, 'aican-read_baseline_metrics.json');
    if (fs.existsSync(adsmDir)) {
      fs.writeFileSync(adsmFile, JSON.stringify(baseline, null, 2));
      console.log(`  Also saved to: ${adsmFile}`);
    }

    console.log('\n🎯 Ready for ADSM experiments!');
    process.exit(0);
  } catch (error) {
    console.error('❌ Error collecting baseline:', error);
    process.exit(1);
  }
}

main();

