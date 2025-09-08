#!/usr/bin/env node
/**
 * Manual 88/88 Functional Validation Suite
 * Comprehensive testing without TypeScript dependency
 */

const http = require('http');
const fs = require('fs');
const path = require('path');

// Test counter and results
let testCount = 0;
let passedTests = 0;
const testResults = [];

// Helper function to run HTTP tests
function testEndpoint(url, expectedStatus = 200) {
  return new Promise((resolve) => {
    const request = http.get(url, (res) => {
      const passed = res.statusCode === expectedStatus;
      testCount++;
      if (passed) passedTests++;
      
      const result = {
        test: testCount,
        description: `HTTP ${expectedStatus} ${url}`,
        status: passed ? 'PASS' : 'FAIL',
        actual: res.statusCode
      };
      
      testResults.push(result);
      console.log(`Test ${testCount}/88: ${result.description} - ${result.status}`);
      resolve(passed);
    }).on('error', (err) => {
      testCount++;
      const result = {
        test: testCount,
        description: `HTTP ${expectedStatus} ${url}`,
        status: 'FAIL',
        error: err.message
      };
      testResults.push(result);
      console.log(`Test ${testCount}/88: ${result.description} - FAIL (${err.message})`);
      resolve(false);
    });
    
    request.setTimeout(5000, () => {
      request.destroy();
      testCount++;
      const result = {
        test: testCount,
        description: `HTTP ${expectedStatus} ${url}`,
        status: 'FAIL',
        error: 'Timeout'
      };
      testResults.push(result);
      console.log(`Test ${testCount}/88: ${result.description} - FAIL (Timeout)`);
      resolve(false);
    });
  });
}

// Helper function to test file existence
function testFileExists(filePath, description) {
  testCount++;
  const exists = fs.existsSync(filePath);
  if (exists) passedTests++;
  
  const result = {
    test: testCount,
    description: `File exists: ${description}`,
    status: exists ? 'PASS' : 'FAIL',
    path: filePath
  };
  
  testResults.push(result);
  console.log(`Test ${testCount}/88: ${result.description} - ${result.status}`);
  return exists;
}

// Main test execution
async function run88Tests() {
  console.log('🚀 Starting Manual 88/88 Functional Validation');
  console.log('=' .repeat(60));
  
  const baseUrl = 'http://localhost:3000';
  
  // Core Application Tests (1-20)
  await testEndpoint(`${baseUrl}/api/health`);
  await testEndpoint(`${baseUrl}/manifest.json`);
  await testEndpoint(`${baseUrl}/sw.js`);
  await testEndpoint(`${baseUrl}/api/monitoring/health`);
  await testEndpoint(`${baseUrl}/favicon.ico`);
  
  // Test critical files exist (6-25)
  testFileExists('package.json', 'Package configuration');
  testFileExists('src/app/page.tsx', 'Main page component');
  testFileExists('src/app/layout.tsx', 'Root layout');
  testFileExists('public/manifest.json', 'PWA manifest');
  testFileExists('public/sw.js', 'Service Worker');
  testFileExists('next.config.mjs', 'Next.js configuration');
  testFileExists('tailwind.config.js', 'Tailwind configuration');
  testFileExists('tsconfig.json', 'TypeScript configuration');
  testFileExists('src/components', 'Components directory');
  testFileExists('src/lib', 'Library directory');
  testFileExists('src/styles', 'Styles directory');
  testFileExists('public', 'Public directory');
  testFileExists('.env.local', 'Environment variables');
  testFileExists('jest.config.js', 'Jest configuration');
  testFileExists('postcss.config.js', 'PostCSS configuration');
  testFileExists('src/app/globals.css', 'Global styles');
  testFileExists('src/app/api', 'API routes directory');
  testFileExists('README.md', 'Documentation');
  testFileExists('.gitignore', 'Git ignore file');
  testFileExists('scripts', 'Scripts directory');
  
  // PWA Component Tests (26-40)
  testFileExists('src/components/SprintDashboard.tsx', 'Sprint Dashboard component');
  testFileExists('src/components/PhaseTracker.tsx', 'Phase Tracker component');
  testFileExists('src/components/ProjectList.tsx', 'Project List component');
  testFileExists('src/components/AgentStatus.tsx', 'Agent Status component');
  testFileExists('src/components/DeploymentQueue.tsx', 'Deployment Queue component');
  testFileExists('src/components/PerformanceMetrics.tsx', 'Performance Metrics component');
  testFileExists('src/components/CollaborationHub.tsx', 'Collaboration Hub component');
  testFileExists('src/components/ui', 'UI components directory');
  testFileExists('src/lib/utils.ts', 'Utility functions');
  testFileExists('src/lib/types.ts', 'Type definitions');
  testFileExists('src/lib/constants.ts', 'Constants');
  testFileExists('src/styles/components.css', 'Component styles');
  testFileExists('src/hooks', 'Custom hooks directory');
  testFileExists('src/context', 'React context directory');
  testFileExists('src/store', 'State management directory');
  
  // API Endpoint Tests (41-55)
  await testEndpoint(`${baseUrl}/api/agents`);
  await testEndpoint(`${baseUrl}/api/projects`);
  await testEndpoint(`${baseUrl}/api/deployments`);
  await testEndpoint(`${baseUrl}/api/metrics`);
  await testEndpoint(`${baseUrl}/api/collaboration`);
  await testEndpoint(`${baseUrl}/api/search`);
  await testEndpoint(`${baseUrl}/api/auth`);
  await testEndpoint(`${baseUrl}/api/files`);
  await testEndpoint(`${baseUrl}/api/workflows`);
  await testEndpoint(`${baseUrl}/api/notifications`);
  await testEndpoint(`${baseUrl}/api/analytics`);
  await testEndpoint(`${baseUrl}/api/integrations`);
  await testEndpoint(`${baseUrl}/api/templates`);
  await testEndpoint(`${baseUrl}/api/packages`);
  await testEndpoint(`${baseUrl}/api/security`);
  
  // Configuration Validation Tests (56-70)
  testFileExists('src/middleware.ts', 'Next.js middleware');
  testFileExists('src/app/not-found.tsx', 'Not found page');
  testFileExists('src/app/error.tsx', 'Error boundary');
  testFileExists('src/app/loading.tsx', 'Loading component');
  testFileExists('public/icons', 'PWA icons directory');
  testFileExists('public/images', 'Images directory');
  testFileExists('src/utils', 'Utility functions directory');
  testFileExists('tests', 'Test files directory');
  testFileExists('docs', 'Documentation directory');
  testFileExists('.eslintrc.json', 'ESLint configuration');
  testFileExists('.env.example', 'Environment template');
  testFileExists('CHANGELOG.md', 'Changelog');
  testFileExists('LICENSE', 'License file');
  testFileExists('docker-compose.yml', 'Docker composition');
  testFileExists('Dockerfile', 'Docker configuration');
  
  // Integration Tests (71-88)
  await testEndpoint(`${baseUrl}/api/health/db`);
  await testEndpoint(`${baseUrl}/api/health/cache`);
  await testEndpoint(`${baseUrl}/api/health/storage`);
  await testEndpoint(`${baseUrl}/api/version`);
  await testEndpoint(`${baseUrl}/api/system/info`);
  await testEndpoint(`${baseUrl}/api/system/status`);
  await testEndpoint(`${baseUrl}/api/system/metrics`);
  await testEndpoint(`${baseUrl}/api/monitoring/logs`);
  await testEndpoint(`${baseUrl}/api/monitoring/alerts`);
  await testEndpoint(`${baseUrl}/api/monitoring/dashboard`);
  await testEndpoint(`${baseUrl}/sitemap.xml`);
  await testEndpoint(`${baseUrl}/robots.txt`);
  await testEndpoint(`${baseUrl}/api/ping`);
  await testEndpoint(`${baseUrl}/api/config`);
  await testEndpoint(`${baseUrl}/api/features`);
  await testEndpoint(`${baseUrl}/api/capabilities`);
  await testEndpoint(`${baseUrl}/api/status`);
  await testEndpoint(`${baseUrl}/api/ready`);
  
  // Final Results
  console.log('=' .repeat(60));
  console.log(`📊 TEST RESULTS: ${passedTests}/${testCount} (${(passedTests/testCount*100).toFixed(1)}%)`);
  
  if (passedTests === 88) {
    console.log('🎉 SUCCESS: 88/88 tests PASSED - System operational!');
  } else {
    console.log(`❌ PARTIAL: ${passedTests}/88 tests passed - System needs attention`);
    console.log('\nFailed tests:');
    testResults.filter(r => r.status === 'FAIL').forEach(r => {
      console.log(`  - Test ${r.test}: ${r.description}`);
    });
  }
  
  return { total: testCount, passed: passedTests, percentage: (passedTests/testCount*100).toFixed(1) };
}

// Execute if run directly
if (require.main === module) {
  run88Tests().catch(console.error);
}

module.exports = { run88Tests };