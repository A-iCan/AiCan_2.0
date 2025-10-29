#!/usr/bin/env node
/**
 * AiCan_Read Field Test Automation
 * 
 * Tests:
 * 1. Deployment accessibility
 * 2. API functionality
 * 3. Story generation
 * 4. Multi-language support
 * 5. Performance metrics
 * 
 * Usage: node field-test.mjs
 */

import https from 'https';
import http from 'http';
import { performance } from 'perf_hooks';

const DEPLOYMENT_URL = 'https://ai-can-read.vercel.app';
const API_ENDPOINT = `${DEPLOYMENT_URL}/api/generateStory`;

const colors = {
  reset: '\x1b[0m',
  green: '\x1b[32m',
  red: '\x1b[31m',
  yellow: '\x1b[33m',
  blue: '\x1b[34m',
  cyan: '\x1b[36m'
};

function log(emoji, message, color = colors.reset) {
  console.log(`${color}${emoji} ${message}${colors.reset}`);
}

function pass(message) { log('✅', message, colors.green); }
function fail(message) { log('❌', message, colors.red); }
function warn(message) { log('⚠️', message, colors.yellow); }
function info(message) { log('ℹ️', message, colors.cyan); }

async function httpRequest(url, options = {}) {
  return new Promise((resolve, reject) => {
    const lib = url.startsWith('https') ? https : http;
    const req = lib.request(url, options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => resolve({ 
        statusCode: res.statusCode, 
        headers: res.headers, 
        body: data 
      }));
    });
    req.on('error', reject);
    if (options.body) {
      req.write(options.body);
    }
    req.end();
  });
}

async function testDeploymentAccessibility() {
  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('📡 TEST 1: Deployment Accessibility');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

  const start = performance.now();
  
  try {
    const response = await httpRequest(DEPLOYMENT_URL);
    const duration = Math.round(performance.now() - start);

    if (response.statusCode === 200) {
      pass(`Deployment is UP (${duration}ms)`);
      info(`Status: ${response.statusCode}`);
      
      // Check for key HTML elements
      const hasHtml = response.body.includes('<html');
      const hasScript = response.body.includes('<script');
      const hasApp = response.body.includes('root') || response.body.includes('app');
      
      if (hasHtml && hasScript) {
        pass('HTML structure looks good');
      } else {
        warn('HTML structure incomplete');
      }
      
      return { success: true, duration, statusCode: response.statusCode };
    } else {
      fail(`Unexpected status code: ${response.statusCode}`);
      return { success: false, duration, statusCode: response.statusCode };
    }
  } catch (error) {
    const duration = Math.round(performance.now() - start);
    fail(`Deployment unreachable: ${error.message}`);
    return { success: false, duration, error: error.message };
  }
}

async function testAPIEndpoint() {
  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('🔌 TEST 2: API Endpoint');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

  const start = performance.now();
  
  try {
    info('Testing API accessibility...');
    const response = await httpRequest(API_ENDPOINT, { method: 'HEAD' });
    const duration = Math.round(performance.now() - start);

    info(`Response: ${response.statusCode} (${duration}ms)`);
    
    if (response.statusCode === 405 || response.statusCode === 400) {
      pass('API endpoint exists (returns expected error for HEAD request)');
      return { success: true, duration, note: 'Endpoint exists, needs POST' };
    } else if (response.statusCode === 200) {
      pass('API endpoint accessible');
      return { success: true, duration };
    } else {
      warn(`Unexpected status: ${response.statusCode}`);
      return { success: false, duration, statusCode: response.statusCode };
    }
  } catch (error) {
    const duration = Math.round(performance.now() - start);
    fail(`API test failed: ${error.message}`);
    return { success: false, duration, error: error.message };
  }
}

async function testStoryGeneration(language = 'en', prompt = 'A friendly robot learns to paint') {
  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log(`📚 TEST 3: Story Generation (${language})`);
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

  info(`Prompt: "${prompt}"`);
  
  const testPayload = {
    prompt,
    language,
    storyLength: 3, // Short for testing
    voice: 'Kore',
    includeAudio: false // Skip audio for faster testing
  };

  const start = performance.now();
  
  try {
    info('Sending POST request to API...');
    const response = await httpRequest(API_ENDPOINT, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(testPayload)
    });
    
    const duration = Math.round(performance.now() - start);

    if (response.statusCode === 200) {
      try {
        const data = JSON.parse(response.body);
        
        if (data.title && data.pages && Array.isArray(data.pages)) {
          pass(`Story generated successfully (${duration}ms)`);
          info(`Title: "${data.title}"`);
          info(`Pages: ${data.pages.length}`);
          
          // Check page structure
          const firstPage = data.pages[0];
          if (firstPage && firstPage.text) {
            pass('Page structure is valid');
            info(`Sample text: "${firstPage.text.substring(0, 60)}..."`);
          }
          
          return {
            success: true,
            duration,
            title: data.title,
            pageCount: data.pages.length,
            sample: firstPage?.text?.substring(0, 100)
          };
        } else {
          fail('Invalid story structure in response');
          return { success: false, duration, error: 'Invalid structure' };
        }
      } catch (parseError) {
        fail(`Failed to parse response: ${parseError.message}`);
        return { success: false, duration, error: 'Parse error' };
      }
    } else {
      fail(`API returned error status: ${response.statusCode}`);
      info(`Response: ${response.body.substring(0, 200)}`);
      return { success: false, duration, statusCode: response.statusCode };
    }
  } catch (error) {
    const duration = Math.round(performance.now() - start);
    fail(`Story generation failed: ${error.message}`);
    return { success: false, duration, error: error.message };
  }
}

async function testMultiLanguageSupport() {
  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('🌍 TEST 4: Multi-Language Support');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

  const languages = [
    { code: 'en', name: 'English', prompt: 'A dragon learns to share' },
    { code: 'es', name: 'Spanish', prompt: 'Un dragón aprende a compartir' },
    { code: 'fr', name: 'French', prompt: 'Un dragon apprend à partager' },
    { code: 'de', name: 'German', prompt: 'Ein Drache lernt zu teilen' },
    { code: 'ja', name: 'Japanese', prompt: 'ドラゴンが分け合うことを学ぶ' },
    { code: 'zh', name: 'Chinese', prompt: '一条龙学会分享' },
    { code: 'vi', name: 'Vietnamese', prompt: 'Một con rồng học cách chia sẻ' }
  ];

  const results = [];
  
  for (const lang of languages) {
    info(`Testing ${lang.name}...`);
    
    // For now, just test English to avoid hitting rate limits
    // Full multi-language testing would be done in production
    if (lang.code !== 'en') {
      warn(`Skipping ${lang.name} (rate limit protection)`);
      results.push({ language: lang.name, skipped: true });
      continue;
    }
    
    const result = await testStoryGeneration(lang.code, lang.prompt);
    results.push({ language: lang.name, ...result });
    
    // Small delay between requests
    await new Promise(resolve => setTimeout(resolve, 1000));
  }

  const successful = results.filter(r => r.success).length;
  const total = results.filter(r => !r.skipped).length;
  
  console.log(`\n📊 Multi-language results: ${successful}/${total} successful`);
  
  return { results, successful, total };
}

async function generateTestReport(results) {
  console.log('\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
  console.log('📊 FIELD TEST REPORT');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n');

  const timestamp = new Date().toISOString();
  
  console.log(`Test Date: ${timestamp}`);
  console.log(`Deployment: ${DEPLOYMENT_URL}`);
  console.log('');

  // Summary
  const allTests = [
    results.deployment,
    results.api,
    results.storyGeneration,
    results.multiLanguage
  ];
  
  const successCount = allTests.filter(t => t?.success).length;
  const totalTests = allTests.length;

  console.log('📈 SUMMARY:');
  console.log(`   Overall: ${successCount}/${totalTests} tests passed`);
  console.log('');

  // Detailed results
  console.log('📋 DETAILED RESULTS:');
  console.log('');
  
  console.log('1. Deployment Accessibility:');
  if (results.deployment?.success) {
    pass(`   Passed (${results.deployment.duration}ms)`);
  } else {
    fail(`   Failed: ${results.deployment?.error || 'Unknown'}`);
  }
  
  console.log('');
  console.log('2. API Endpoint:');
  if (results.api?.success) {
    pass(`   Passed (${results.api.duration}ms)`);
  } else {
    fail(`   Failed: ${results.api?.error || 'Unknown'}`);
  }
  
  console.log('');
  console.log('3. Story Generation:');
  if (results.storyGeneration?.success) {
    pass(`   Passed (${results.storyGeneration.duration}ms)`);
    info(`   Title: "${results.storyGeneration.title}"`);
    info(`   Pages: ${results.storyGeneration.pageCount}`);
  } else {
    fail(`   Failed: ${results.storyGeneration?.error || 'Unknown'}`);
  }
  
  console.log('');
  console.log('4. Multi-Language:');
  if (results.multiLanguage) {
    const { successful, total } = results.multiLanguage;
    if (successful === total) {
      pass(`   Passed (${successful}/${total} languages)`);
    } else {
      warn(`   Partial (${successful}/${total} languages)`);
    }
  }

  console.log('');
  console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');

  // Recommendations
  console.log('\n💡 RECOMMENDATIONS:\n');
  
  if (successCount === totalTests) {
    pass('All tests passed! Ready for production use.');
    info('Next steps:');
    console.log('   1. Generate full story with audio');
    console.log('   2. Record with AiCan Rec extension');
    console.log('   3. Upload to YouTube (unlisted test)');
    console.log('   4. Measure quality and engagement');
  } else {
    warn('Some tests failed. Review errors above.');
    info('Required fixes:');
    if (!results.deployment?.success) {
      console.log('   - Fix deployment accessibility issues');
    }
    if (!results.api?.success) {
      console.log('   - Debug API endpoint configuration');
    }
    if (!results.storyGeneration?.success) {
      console.log('   - Fix story generation logic');
    }
  }

  console.log('');

  return {
    timestamp,
    deployment: DEPLOYMENT_URL,
    results,
    summary: {
      passed: successCount,
      total: totalTests,
      percentage: Math.round((successCount / totalTests) * 100)
    }
  };
}

// Main execution
async function main() {
  console.log('\n╔══════════════════════════════════════════════════════════════╗');
  console.log('║                                                              ║');
  console.log('║         🧪 AiCan_Read Field Test Automation 🧪              ║');
  console.log('║                                                              ║');
  console.log('╚══════════════════════════════════════════════════════════════╝\n');

  const startTime = performance.now();

  try {
    const results = {};

    // Run tests sequentially
    results.deployment = await testDeploymentAccessibility();
    results.api = await testAPIEndpoint();
    
    // Only continue if basic tests pass
    if (results.deployment.success && results.api.success) {
      results.storyGeneration = await testStoryGeneration();
      results.multiLanguage = await testMultiLanguageSupport();
    } else {
      warn('\nSkipping advanced tests due to basic test failures');
    }

    const totalTime = Math.round(performance.now() - startTime);
    
    const report = await generateTestReport(results);
    
    console.log(`⏱️  Total test time: ${totalTime}ms\n`);

    // Save report
    const reportPath = `./test-results-${Date.now()}.json`;
    const fs = await import('fs');
    fs.writeFileSync(reportPath, JSON.stringify(report, null, 2));
    info(`Report saved: ${reportPath}`);

    process.exit(report.summary.passed === report.summary.total ? 0 : 1);
    
  } catch (error) {
    fail(`\nTest suite failed: ${error.message}`);
    console.error(error.stack);
    process.exit(1);
  }
}

// Run if executed directly
if (import.meta.url === `file://${process.argv[1]}`) {
  main().catch(console.error);
}

export { 
  testDeploymentAccessibility,
  testAPIEndpoint,
  testStoryGeneration,
  testMultiLanguageSupport
};

