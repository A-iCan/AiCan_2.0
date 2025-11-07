// Automated Load Test with Performance Tracing
// Task #552 - API Load Testing Automation
// Correlation ID: cursor-1-automated-load-test-20251107T110000Z

const puppeteer = require('puppeteer');
const fs = require('fs');
const path = require('path');

/**
 * Automated load test with performance tracing
 * 
 * Features:
 * - Automated browser launch with DevTools
 * - Performance trace recording via CDP
 * - Load test execution (100 requests)
 * - Trace export for Gemini API analysis
 * 
 * Usage:
 *   node scripts/automated-load-test.js
 */
async function automatedLoadTest() {
  console.log('🚀 Starting automated load test for Task #552...');
  
  const browser = await puppeteer.launch({
    headless: false, // Required for DevTools AI features
    devtools: true,  // Open DevTools automatically
    args: [
      '--disable-web-security',
      '--disable-features=IsolateOrigins,site-per-process'
    ]
  });
  
  try {
    const page = await browser.newPage();
    
    // Enable Performance domain via Chrome DevTools Protocol
    const client = await page.target().createCDPSession();
    await client.send('Performance.enable');
    await client.send('Runtime.enable');
    
    // Start performance tracing
    console.log('📊 Starting performance trace recording...');
    await client.send('Tracing.start', {
      categories: [
        '-*',
        'devtools.timeline',
        'v8',
        'blink.console',
        'blink.user_timing',
        'blink.console',
        'disabled-by-default-devtools.timeline',
        'disabled-by-default-devtools.timeline.frame',
        'disabled-by-default-devtools.timeline.stack',
        'disabled-by-default-v8.cpu_profiler',
        'disabled-by-default-v8.cpu_profiler.hires'
      ],
      options: 'sampling-frequency=10000'
    });
    
    // Navigate to application
    console.log('🌐 Navigating to application...');
    await page.goto('https://binh-xap-sam.vercel.app', {
      waitUntil: 'networkidle2',
      timeout: 30000
    });
    
    // Wait for app to load
    await page.waitForTimeout(2000);
    
    // Load the load test function into page context
    const loadTestScript = fs.readFileSync(
      path.join(__dirname, 'load-test-task-552.js'),
      'utf-8'
    );
    
    // Execute load test
    console.log('⚡ Executing load test (100 requests, 10 concurrent)...');
    const startTime = Date.now();
    
    const results = await page.evaluate(async (script) => {
      // Evaluate the load test script
      eval(script);
      
      // Run the load test
      return await loadTestBSXAPI(100, 10);
    }, loadTestScript);
    
    const totalTime = Date.now() - startTime;
    
    console.log('✅ Load test complete!');
    console.log(`📊 Results: ${results.successful}/${results.totalRequests} successful`);
    console.log(`⏱️  Total time: ${totalTime}ms`);
    console.log(`📈 Average latency: ${results.avgLatency}`);
    console.log(`📈 P95 latency: ${results.p95Latency}`);
    console.log(`📈 Throughput: ${results.throughput} req/s`);
    
    // Stop tracing and collect trace data
    console.log('📊 Stopping performance trace...');
    const traceBuffer = await new Promise((resolve) => {
      const traceChunks = [];
      client.on('Tracing.dataCollected', (chunk) => {
        traceChunks.push(chunk);
      });
      client.on('Tracing.tracingComplete', () => {
        resolve(traceChunks);
      });
      client.send('Tracing.end');
    });
    
    // Save trace data for analysis
    const traceDir = path.join(__dirname, '..', 'performance-traces');
    if (!fs.existsSync(traceDir)) {
      fs.mkdirSync(traceDir, { recursive: true });
    }
    
    const traceFile = path.join(
      traceDir,
      `trace-task-552-${Date.now()}.json`
    );
    
    fs.writeFileSync(traceFile, JSON.stringify({
      timestamp: new Date().toISOString(),
      correlationId: 'cursor-1-automated-load-test-20251107T110000Z',
      loadTestResults: results,
      traceEvents: traceBuffer,
      metadata: {
        totalRequests: results.totalRequests,
        successful: results.successful,
        failed: results.failed,
        avgLatency: results.avgLatency,
        p95Latency: results.p95Latency,
        p99Latency: results.p99Latency,
        throughput: results.throughput
      }
    }, null, 2));
    
    console.log(`💾 Trace saved to: ${traceFile}`);
    
    // Save results summary
    const summaryFile = path.join(traceDir, `summary-task-552-${Date.now()}.json`);
    fs.writeFileSync(summaryFile, JSON.stringify({
      timestamp: new Date().toISOString(),
      correlationId: 'cursor-1-automated-load-test-20251107T110000Z',
      results: results,
      traceFile: traceFile
    }, null, 2));
    
    console.log(`📋 Summary saved to: ${summaryFile}`);
    
    return {
      results,
      traceFile,
      summaryFile
    };
    
  } catch (error) {
    console.error('❌ Error during load test:', error);
    throw error;
  } finally {
    await browser.close();
  }
}

// Run if executed directly
if (require.main === module) {
  automatedLoadTest()
    .then((output) => {
      console.log('\n✅ Automation complete!');
      console.log(`📊 Trace file: ${output.traceFile}`);
      console.log(`📋 Summary file: ${output.summaryFile}`);
      console.log('\n💡 Next step: Run analyze-trace.py to analyze with Gemini API');
      process.exit(0);
    })
    .catch((error) => {
      console.error('❌ Automation failed:', error);
      process.exit(1);
    });
}

module.exports = { automatedLoadTest };

