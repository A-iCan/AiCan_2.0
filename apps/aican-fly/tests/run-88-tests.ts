#!/usr/bin/env node
/**
 * 88/88 Test Suite Runner
 * Executes comprehensive testing and validates production readiness
 */

import { testRunner } from './e2e/comprehensive-test-suite';

async function main() {
  console.log('🎯 AICAN FLY - 88/88 PRODUCTION READINESS VALIDATION');
  console.log('='.repeat(60));
  console.log('Validating system readiness for production deployment...\n');

  try {
    const results = await testRunner.runFullSuite();
    
    console.log('\n📈 FINAL RESULTS:');
    console.log(`Tests Executed: ${results.total}/88`);
    console.log(`Success Rate: ${((results.passed / 88) * 100).toFixed(1)}%`);
    
    if (results.total === 88 && results.failed === 0) {
      console.log('\n🎉 SUCCESS: System passes 88/88 tests - PRODUCTION READY!');
      process.exit(0);
    } else {
      console.log(`\n⚠️  WARNING: ${88 - results.passed} tests failing - Production deployment blocked`);
      process.exit(1);
    }
    
  } catch (error) {
    console.error('\n❌ CRITICAL ERROR: Test execution failed');
    console.error(error);
    process.exit(1);
  }
}

if (require.main === module) {
  main();
}