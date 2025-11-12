#!/usr/bin/env node

/**
 * BSX API Deployment Verification Script
 * Verifies all API endpoints are working correctly
 */

const BASE_URL = process.env.BSX_API_URL || 'https://binh-xap-sam.vercel.app';

async function verify(endpoint, options = {}) {
  const url = `${BASE_URL}${endpoint}`;
  console.log(`\n🔍 Testing: ${endpoint}`);

  try {
    const response = await fetch(url, {
      method: options.method || 'GET',
      headers: {
        'Content-Type': 'application/json',
        ...options.headers
      },
      body: options.body ? JSON.stringify(options.body) : undefined
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }

    const data = await response.json();
    console.log(`✅ ${endpoint} - Status: ${response.status}`);
    console.log(`   Response:`, JSON.stringify(data).substring(0, 100) + '...');
    return true;
  } catch (error) {
    console.error(`❌ ${endpoint} - Error: ${error.message}`);
    return false;
  }
}

async function main() {
  console.log(`\n🚀 BSX API Deployment Verification`);
  console.log(`   Base URL: ${BASE_URL}\n`);

  const results = [];

  // Test 1: Health Check
  results.push(await verify('/api/bsx/health'));

  // Test 2: Random Hand Generation
  results.push(await verify('/api/bsx/random-hand'));

  // Test 3: Hand Analysis
  results.push(await verify('/api/bsx/analyze', {
    method: 'POST',
    body: {
      cards: ['AH', 'KH', 'QH', 'JH', 'TH', '9H', '8H', '7H', '6H', '5H', '4H', '3H', '2H'],
      beam: { backTopK: 80, middleTopK: 80 }
    }
  }));

  // Summary
  const passed = results.filter(r => r).length;
  const total = results.length;

  console.log(`\n${'='.repeat(50)}`);
  console.log(`📊 Results: ${passed}/${total} tests passed`);

  if (passed === total) {
    console.log(`✅ All endpoints verified successfully!\n`);
    process.exit(0);
  } else {
    console.log(`❌ Some endpoints failed verification\n`);
    process.exit(1);
  }
}

main().catch(error => {
  console.error('Fatal error:', error);
  process.exit(1);
});
