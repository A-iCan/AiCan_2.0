#!/usr/bin/env node

/**
 * iRAD Commerce Evolution Test Runner
 * Executes comprehensive test suite for all iRAD functionality
 */

import { IRADTestRunner } from '../lib/irad/test-suite.js';

async function main() {
  console.log('🚀 iRAD Commerce Evolution - Test Runner');
  console.log('==========================================\n');

  const baseUrl = process.env.NEXT_PUBLIC_APP_URL || 'http://localhost:3007';
  
  console.log(`🌐 Testing against: ${baseUrl}`);
  console.log(`📅 Test execution started: ${new Date().toISOString()}\n`);

  try {
    // Initialize test runner
    const testRunner = new IRADTestRunner(baseUrl);
    
    // Run all tests
    const results = await testRunner.runAllTests();
    
    // Print results
    IRADTestRunner.printResults(results);
    
    // Determine exit code
    const exitCode = results.failedTests > 0 ? 1 : 0;
    
    if (exitCode === 0) {
      console.log('\n🎉 All tests passed! iRAD deployment is successful.');
    } else {
      console.log(`\n💥 ${results.failedTests} test(s) failed. Please review and fix issues.`);
    }
    
    process.exit(exitCode);
    
  } catch (error) {
    console.error('\n💥 Test execution failed:', error);
    console.error('Stack trace:', error.stack);
    process.exit(1);
  }
}

// Execute if run directly
if (import.meta.url === `file://${process.argv[1]}`) {
  main().catch(console.error);
}

export { main };