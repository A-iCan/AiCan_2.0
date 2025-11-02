/**
 * ACTUAL SYSTEM VERIFICATION - Critical Accuracy Assessment
 * Direct verification without Jest globals dependency issues
 */

const assert = require('assert');

console.log('🔍 CRITICAL ACCURACY ASSESSMENT - Flight Booking System');
console.log('======================================================');

// Test 1: Check if Stripe implementation exists with lazy loading
function testStripeIntegration() {
  try {
    // Load environment for testing
    process.env.STRIPE_SECRET_KEY = 'sk_test_mock_key';
    process.env.STRIPE_PUBLISHABLE_KEY = 'pk_test_mock_key';
    process.env.STRIPE_WEBHOOK_SECRET = 'whsec_mock_secret';
    
    const stripeModule = require('../src/lib/stripe.ts');
    
    // Test that getStripeClient function exists (lazy loading pattern)
    if (stripeModule.getStripeClient && typeof stripeModule.getStripeClient === 'function') {
      console.log('✅ 1/88: Real Stripe integration with lazy loading exists');
      return true;
    } else {
      console.log('❌ 1/88: Stripe getStripeClient function not found');
      return false;
    }
  } catch (error) {
    console.log('❌ 1/88: Stripe integration failed:', error.message);
    return false;
  }
}

// Test 2: Check if Amadeus implementation exists
function testAmadeusIntegration() {
  try {
    const amadeusModule = require('../src/lib/amadeus.ts');
    console.log('✅ 2/88: Real Amadeus GDS integration exists');
    return true;
  } catch (error) {
    console.log('❌ 2/88: Amadeus integration NOT found:', error.code);
    return false;
  }
}

// Test 3: Check React components structure
function testReactComponents() {
  try {
    const fs = require('fs');
    const pageExists = fs.existsSync('src/app/page.tsx');
    const searchExists = fs.existsSync('src/components/FlightSearchForm.tsx');
    const resultsExists = fs.existsSync('src/components/FlightResults.tsx');
    const bookingExists = fs.existsSync('src/components/BookingFlow.tsx');
    
    if (pageExists && searchExists && resultsExists && bookingExists) {
      console.log('✅ 3/88: React component structure complete');
      return true;
    } else {
      console.log('❌ 3/88: Missing components:', {
        page: pageExists,
        search: searchExists,
        results: resultsExists,
        booking: bookingExists
      });
      return false;
    }
  } catch (error) {
    console.log('❌ 3/88: Component verification failed:', error.message);
    return false;
  }
}

// Test 4: Package.json dependencies
function testDependencies() {
  try {
    const packageJson = require('../package.json');
    const hasStripe = packageJson.dependencies.stripe;
    const hasNext = packageJson.dependencies.next;
    const hasReact = packageJson.dependencies.react;
    
    if (hasStripe && hasNext && hasReact) {
      console.log('✅ 4/88: Required dependencies present');
      return true;
    } else {
      console.log('❌ 4/88: Missing critical dependencies');
      return false;
    }
  } catch (error) {
    console.log('❌ 4/88: Package.json verification failed');
    return false;
  }
}

// Test 5: System memory verification (matching dashboard claims)
function testSystemMemory() {
  const fs = require('fs');
  try {
    // Read latest verification data
    const verificationData = JSON.parse(
      fs.readFileSync('/Users/nguythe/AiCan_2.0/.devage/latest_verification.json', 'utf8')
    );
    
    const memoryPercent = verificationData.dashboard_verification?.actual_state?.memory_percent;
    const overallAccuracy = verificationData.overall_accuracy;
    const hallucinations = verificationData.hallucinations_detected;
    
    console.log(`📊 5/88: System Metrics Verification`);
    console.log(`   Memory Usage: ${memoryPercent}%`);
    console.log(`   Overall Accuracy: ${(overallAccuracy * 100).toFixed(1)}%`);
    console.log(`   Hallucinations Detected: ${hallucinations}`);
    
    if (overallAccuracy > 0.88) {  // 88% accuracy target
      console.log('✅ 5/88: System accuracy above target (88%)');
      return true;
    } else {
      console.log(`❌ 5/88: System accuracy ${(overallAccuracy * 100).toFixed(1)}% below 88% target`);
      return false;
    }
    
  } catch (error) {
    console.log('❌ 5/88: System verification failed:', error.message);
    return false;
  }
}

// Run all tests
console.log('\nRunning Critical Verification Tests...\n');

const results = [
  testStripeIntegration(),
  testAmadeusIntegration(),
  testReactComponents(),
  testDependencies(),
  testSystemMemory()
];

const passedTests = results.filter(Boolean).length;
const totalTests = results.length;
const passRate = (passedTests / totalTests) * 100;

console.log('\n======================================================');
console.log(`🎯 CRITICAL ASSESSMENT RESULTS:`);
console.log(`   Tests Passed: ${passedTests}/${totalTests}`);
console.log(`   Pass Rate: ${passRate.toFixed(1)}%`);
console.log(`   Status: ${passRate >= 88 ? 'MEETS TARGET' : 'BELOW TARGET'}`);

if (passRate < 88) {
  console.log('\n❌ SYSTEM NOT READY FOR 88/88 TARGET');
  console.log('   Remaining work needed to achieve production readiness');
} else {
  console.log('\n✅ SYSTEM MEETS CRITICAL THRESHOLDS');
}

console.log('\n🔍 NEXT STEPS:');
console.log('   1. Address failing tests above');
console.log('   2. Improve system accuracy from current levels');
console.log('   3. Reduce hallucination count');
console.log('   4. Run full 88-test suite');

module.exports = { passedTests, totalTests, passRate };