#!/usr/bin/env node

// AiCan Fly Arrival API Test Script
// Tests the arrival search endpoint with evaluation dataset

const fs = require('fs');
const path = require('path');

const API_BASE = process.env.API_BASE || 'http://localhost:3000';
const TIMEOUT_MS = 10000;

async function testArrivalAPI() {
  console.log('🧪 AiCan Fly Arrival API Test Suite');
  console.log(`📡 Testing against: ${API_BASE}/api/arrivals`);

  try {
    // Load evaluation dataset
    const evalData = JSON.parse(
      fs.readFileSync(path.join(__dirname, 'arrivals-eval.json'), 'utf8')
    );

    console.log(`📋 Running ${evalData.test_cases.length} test cases...\n`);

    const results = [];

    for (const testCase of evalData.test_cases) {
      const startTime = Date.now();

      try {
        console.log(`⏳ Testing: ${testCase.description}`);

        const response = await fetch(`${API_BASE}/api/arrivals`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify(testCase.input),
          signal: AbortSignal.timeout(TIMEOUT_MS)
        });

        const responseTime = Date.now() - startTime;
        const data = await response.json();

        const result = {
          test_id: testCase.id,
          status: response.ok ? 'PASS' : 'FAIL',
          response_time_ms: responseTime,
          http_status: response.status,
          json_parsed: !!data,
          has_flights: data.plan?.flights?.length > 0,
          segments_count: data.plan?.flights?.length || 0,
          warnings_count: data.plan?.warnings?.length || 0,
          confidence: data.plan?.metadata?.confidence || 'unknown'
        };

        if (response.ok && data.plan) {
          console.log(`  ✅ ${responseTime}ms - ${result.segments_count} segments, ${result.warnings_count} warnings`);
        } else {
          console.log(`  ❌ ${response.status} - ${data.error || 'Unknown error'}`);
        }

        results.push(result);

      } catch (error) {
        console.log(`  💥 ERROR: ${error.message}`);
        results.push({
          test_id: testCase.id,
          status: 'ERROR',
          response_time_ms: Date.now() - startTime,
          error: error.message
        });
      }
    }

    // Calculate summary metrics
    const summary = {
      total_tests: results.length,
      passed: results.filter(r => r.status === 'PASS').length,
      failed: results.filter(r => r.status === 'FAIL').length,
      errors: results.filter(r => r.status === 'ERROR').length,
      avg_response_time: Math.round(
        results.reduce((sum, r) => sum + (r.response_time_ms || 0), 0) / results.length
      ),
      p95_response_time: Math.round(
        results.map(r => r.response_time_ms || 0).sort((a, b) => a - b)[Math.floor(results.length * 0.95)]
      )
    };

    console.log('\\n📊 Test Summary:');
    console.log(`✅ Passed: ${summary.passed}/${summary.total_tests} (${Math.round(summary.passed/summary.total_tests*100)}%)`);
    console.log(`❌ Failed: ${summary.failed}`);
    console.log(`💥 Errors: ${summary.errors}`);
    console.log(`⏱️  Average response: ${summary.avg_response_time}ms`);
    console.log(`📈 P95 response: ${summary.p95_response_time}ms`);

    // Performance evaluation
    const target_p95 = evalData.performance_targets.p95_latency_ms;
    const target_success = evalData.performance_targets.success_rate_percent;
    const actual_success = Math.round(summary.passed / summary.total_tests * 100);

    console.log('\\n🎯 Performance vs Targets:');
    console.log(`P95 Latency: ${summary.p95_response_time}ms (target: ${target_p95}ms) ${summary.p95_response_time <= target_p95 ? '✅' : '❌'}`);
    console.log(`Success Rate: ${actual_success}% (target: ${target_success}%) ${actual_success >= target_success ? '✅' : '❌'}`);

    // Save detailed results
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const resultsFile = path.join(__dirname, `arrivals-test-results-${timestamp}.json`);

    fs.writeFileSync(resultsFile, JSON.stringify({
      timestamp: new Date().toISOString(),
      summary,
      results,
      performance_targets: evalData.performance_targets
    }, null, 2));

    console.log(`\\n📄 Detailed results saved: ${resultsFile}`);

    return summary.passed === summary.total_tests;

  } catch (error) {
    console.error('Test suite error:', error);
    return false;
  }
}

// Health check test
async function testHealthEndpoint() {
  try {
    console.log('🏥 Testing health endpoint...');
    const response = await fetch(`${API_BASE}/api/arrivals`);
    const data = await response.json();

    if (response.ok && data.status === 'healthy') {
      console.log('✅ Health check passed');
      console.log(`📋 Features: ${data.config.features.join(', ')}`);
      return true;
    } else {
      console.log('❌ Health check failed');
      return false;
    }
  } catch (error) {
    console.log(`💥 Health check error: ${error.message}`);
    return false;
  }
}

// Main execution
async function main() {
  const healthOk = await testHealthEndpoint();
  if (!healthOk) {
    console.log('⚠️  Health check failed - API may not be ready');
    process.exit(1);
  }

  console.log('');
  const allTestsPassed = await testArrivalAPI();

  if (allTestsPassed) {
    console.log('\\n🎉 All tests passed! API ready for promotion to Vercel.');
    process.exit(0);
  } else {
    console.log('\\n⚠️  Some tests failed. Review results before promotion.');
    process.exit(1);
  }
}

if (require.main === module) {
  main();
}
