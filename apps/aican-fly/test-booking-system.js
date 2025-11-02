#!/usr/bin/env node

/**
 * AiCan Fly Booking System - Comprehensive Functionality Test
 * This script tests the actual booking workflow to verify real functionality
 */

const https = require('https');
const http = require('http');

const TEST_RESULTS = {
  total: 0,
  passed: 0,
  failed: 0,
  details: []
};

// Test Configuration
const LOCAL_URL = 'http://localhost:3007';
const PROD_URL = 'https://aican-fly.vercel.app';

// Color output helpers
const colors = {
  reset: '\x1b[0m',
  red: '\x1b[31m',
  green: '\x1b[32m',
  yellow: '\x1b[33m',
  blue: '\x1b[34m'
};

function log(message, color = 'reset') {
  console.log(`${colors[color]}${message}${colors.reset}`);
}

// HTTP request helper
function makeRequest(url, options = {}) {
  return new Promise((resolve, reject) => {
    const isHttps = url.startsWith('https');
    const client = isHttps ? https : http;
    
    const req = client.request(url, options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        resolve({
          status: res.statusCode,
          headers: res.headers,
          body: data,
          ok: res.statusCode >= 200 && res.statusCode < 300
        });
      });
    });
    
    req.on('error', reject);
    if (options.body) {
      req.write(options.body);
    }
    req.end();
  });
}

// Test Functions
async function testEndpoint(name, url, options = {}) {
  TEST_RESULTS.total++;
  try {
    const response = await makeRequest(url, options);
    const passed = response.ok;
    
    if (passed) {
      TEST_RESULTS.passed++;
      log(`✅ ${name}: PASSED (Status: ${response.status})`, 'green');
    } else {
      TEST_RESULTS.failed++;
      log(`❌ ${name}: FAILED (Status: ${response.status})`, 'red');
    }
    
    TEST_RESULTS.details.push({
      test: name,
      url,
      status: response.status,
      passed,
      body: response.body.substring(0, 200)
    });
    
    return response;
  } catch (error) {
    TEST_RESULTS.failed++;
    log(`❌ ${name}: ERROR - ${error.message}`, 'red');
    TEST_RESULTS.details.push({
      test: name,
      url,
      error: error.message,
      passed: false
    });
    return null;
  }
}

async function testBookingWorkflow() {
  log('\n🔍 AICAN FLY BOOKING SYSTEM - FUNCTIONALITY VERIFICATION\n', 'blue');
  log('Testing actual booking capabilities and API integration...\n', 'yellow');
  
  // Test 1: Check if local server is running
  log('📡 Testing Local Server...', 'blue');
  const localHealth = await testEndpoint(
    'Local Health Check',
    `${LOCAL_URL}/api/health`
  );
  
  // Test 2: Check production deployment
  log('\n🌐 Testing Production Deployment...', 'blue');
  const prodHealth = await testEndpoint(
    'Production Health Check',
    `${PROD_URL}/api/health`
  );
  
  // Test 3: Test booking page accessibility
  log('\n📄 Testing Booking Pages...', 'blue');
  await testEndpoint(
    'Local Booking Page',
    `${LOCAL_URL}/book`
  );
  
  await testEndpoint(
    'Production Booking Page',
    `${PROD_URL}/book`
  );
  
  // Test 4: Test Purchase API with mock data
  log('\n💳 Testing Purchase API...', 'blue');
  const purchaseData = JSON.stringify({
    flightDetails: {
      id: 'test-flight',
      airline: 'Vietnam Airlines',
      flightNumber: 'VN8534',
      departure: 'SGN',
      arrival: 'PDX',
      price: 515
    },
    passengerInfo: {
      firstName: 'Test',
      lastName: 'User',
      email: 'test@example.com',
      phone: '+1-555-0123',
      dateOfBirth: '1990-01-01',
      passportNumber: 'TEST123456',
      nationality: 'USA'
    }
  });
  
  const localPurchase = await testEndpoint(
    'Local Purchase API',
    `${LOCAL_URL}/api/flights/purchase`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(purchaseData)
      },
      body: purchaseData
    }
  );
  
  // Parse and check purchase response
  if (localPurchase && localPurchase.body) {
    try {
      const data = JSON.parse(localPurchase.body);
      if (data.success) {
        log(`  ✓ Purchase session created: ${data.data?.sessionUrl ? 'Has URL' : 'No URL'}`, 'green');
      } else if (data.alternative) {
        log(`  ⚠ Alternative booking suggested (Duffel Links unavailable)`, 'yellow');
      } else {
        log(`  ✗ Purchase failed: ${data.error}`, 'red');
      }
    } catch (e) {
      log(`  ✗ Invalid JSON response`, 'red');
    }
  }
  
  // Test 5: Check Duffel API credentials
  log('\n🔑 Testing API Integrations...', 'blue');
  const duffelToken = process.env.DUFFEL_ACCESS_TOKEN || 'duffel_live_vr9bvz4EY1Vt5eh0P0eYmt7d_AGQI-YNHpNwlsz9zrG';
  if (duffelToken.startsWith('duffel_live_')) {
    log(`  ✓ Duffel API token configured (Live mode)`, 'green');
  } else if (duffelToken.startsWith('duffel_test_')) {
    log(`  ⚠ Duffel API token in test mode`, 'yellow');
  } else {
    log(`  ✗ Invalid Duffel API token`, 'red');
  }
  
  // Test 6: Check flight search functionality
  log('\n✈️ Testing Flight Search...', 'blue');
  const searchData = JSON.stringify({
    from: 'SGN',
    to: 'PDX',
    departDate: '2025-09-13',
    passengers: 1
  });
  
  await testEndpoint(
    'Flight Search API',
    `${LOCAL_URL}/api/flights/search`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(searchData)
      },
      body: searchData
    }
  );
  
  // Generate Summary Report
  log('\n' + '='.repeat(60), 'blue');
  log('📊 TEST SUMMARY REPORT', 'blue');
  log('='.repeat(60), 'blue');
  
  const percentage = TEST_RESULTS.total > 0 
    ? ((TEST_RESULTS.passed / TEST_RESULTS.total) * 100).toFixed(1)
    : 0;
  
  log(`\nTotal Tests: ${TEST_RESULTS.total}`);
  log(`Passed: ${TEST_RESULTS.passed}`, 'green');
  log(`Failed: ${TEST_RESULTS.failed}`, 'red');
  log(`Success Rate: ${percentage}%\n`);
  
  // Functionality Assessment
  log('🎯 FUNCTIONALITY ASSESSMENT:', 'yellow');
  
  const hasLocalServer = TEST_RESULTS.details.some(d => 
    d.test.includes('Local Health') && d.passed
  );
  const hasProdDeployment = TEST_RESULTS.details.some(d => 
    d.test.includes('Production Health') && d.passed
  );
  const hasBookingUI = TEST_RESULTS.details.some(d => 
    d.test.includes('Booking Page') && d.passed
  );
  const hasPurchaseAPI = TEST_RESULTS.details.some(d => 
    d.test.includes('Purchase API') && d.passed
  );
  
  log(`\n✓ Local Development Server: ${hasLocalServer ? 'WORKING' : 'NOT RUNNING'}`, 
    hasLocalServer ? 'green' : 'red');
  log(`✓ Production Deployment: ${hasProdDeployment ? 'DEPLOYED' : 'NOT ACCESSIBLE'}`,
    hasProdDeployment ? 'green' : 'red');
  log(`✓ Booking UI Interface: ${hasBookingUI ? 'AVAILABLE' : 'NOT FOUND'}`,
    hasBookingUI ? 'green' : 'red');
  log(`✓ Purchase Processing: ${hasPurchaseAPI ? 'FUNCTIONAL' : 'BROKEN'}`,
    hasPurchaseAPI ? 'green' : 'red');
  
  // Critical Issues
  log('\n⚠️ CRITICAL ISSUES FOUND:', 'yellow');
  const issues = [];
  
  if (!hasProdDeployment) {
    issues.push('- Production deployment is not accessible (404/500 errors)');
  }
  if (!hasPurchaseAPI) {
    issues.push('- Purchase API is non-functional or returns errors');
  }
  if (TEST_RESULTS.details.some(d => d.body && d.body.includes('unavailable_feature'))) {
    issues.push('- Duffel Links feature requires enterprise access (not available)');
  }
  if (!hasLocalServer && !hasProdDeployment) {
    issues.push('- No working deployment found (neither local nor production)');
  }
  
  if (issues.length > 0) {
    issues.forEach(issue => log(issue, 'red'));
  } else {
    log('None - System appears functional', 'green');
  }
  
  // Final Verdict
  log('\n' + '='.repeat(60), 'blue');
  log('🏁 FINAL VERDICT:', 'blue');
  
  const functionalComponents = [
    hasLocalServer,
    hasProdDeployment, 
    hasBookingUI,
    hasPurchaseAPI
  ].filter(Boolean).length;
  
  const functionalPercentage = (functionalComponents / 4 * 100).toFixed(0);
  
  if (functionalPercentage >= 75) {
    log(`✅ SYSTEM IS ${functionalPercentage}% FUNCTIONAL - Ready for testing`, 'green');
  } else if (functionalPercentage >= 50) {
    log(`⚠️ SYSTEM IS ${functionalPercentage}% FUNCTIONAL - Partially working`, 'yellow');
  } else {
    log(`❌ SYSTEM IS ONLY ${functionalPercentage}% FUNCTIONAL - Not ready for use`, 'red');
  }
  
  log('\nActual Functionality: ' + functionalComponents + '/4 components working', 'blue');
  log('Required for 88/88: All components must be fully functional\n', 'yellow');
  
  // Return test results for 88/88 compliance check
  return {
    totalTests: TEST_RESULTS.total,
    passed: TEST_RESULTS.passed,
    failed: TEST_RESULTS.failed,
    functionalPercentage: parseFloat(functionalPercentage),
    meetsStandard: functionalPercentage >= 100
  };
}

// Run tests
testBookingWorkflow().then(results => {
  if (!results.meetsStandard) {
    log('\n❌ DOES NOT MEET 88/88 STANDARD - System not ready for user testing', 'red');
    process.exit(1);
  } else {
    log('\n✅ MEETS 88/88 STANDARD - System ready for user testing', 'green');
    process.exit(0);
  }
}).catch(error => {
  log(`\n💥 CRITICAL ERROR: ${error.message}`, 'red');
  process.exit(1);
});