// Automated Load Test with Performance Tracing
// Task #552 - API Load Testing Automation
// Correlation ID: cursor-1-automated-load-test-20251107T110000Z

import puppeteer from 'puppeteer';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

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
  
  // Determine headless mode based on environment
  // CI/CD environments (GitHub Actions) are headless by default
  const isCI = process.env.CI === 'true' || process.env.HEADLESS === 'true';
  const headlessMode = isCI ? true : false;
  const devtoolsMode = !isCI; // Only open DevTools in local development
  
  console.log(`🔧 Environment: ${isCI ? 'CI/CD (headless)' : 'Local (with DevTools)'}`);
  
  let browser;
  try {
    browser = await puppeteer.launch({
      headless: headlessMode,
      devtools: devtoolsMode,
      args: [
        '--no-sandbox', // Required for CI/CD environments
        '--disable-setuid-sandbox', // Required for CI/CD environments
        '--disable-dev-shm-usage', // Prevents shared memory issues in CI/CD
        '--disable-web-security',
        '--disable-features=IsolateOrigins,site-per-process'
      ]
    });
  } catch (error) {
    console.error('❌ Failed to launch browser:', error.message);
    throw new Error(`Browser launch failed: ${error.message}`);
  }
  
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
    
    // Inject load test function directly into page context
    const loadTestFunction = `
      async function loadTestBSXAPI(iterations = 100, concurrency = 10) {
        const results = [];
        const errors = [];
        const startTime = performance.now();
        
        function generateRandomHand() {
          const ranks = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K'];
          const suits = ['S', 'H', 'C', 'D'];
          const cards = [];
          const used = new Set();
          
          while (cards.length < 13) {
            const rank = ranks[Math.floor(Math.random() * ranks.length)];
            const suit = suits[Math.floor(Math.random() * suits.length)];
            const card = rank + suit;
            
            if (!used.has(card)) {
              used.add(card);
              cards.push(card);
            }
          }
          
          return cards;
        }
        
        async function processBatch(batchNum) {
          const promises = [];
          
          for (let i = 0; i < concurrency; i++) {
            const iteration = batchNum * concurrency + i;
            if (iteration >= iterations) break;
            
            const promise = (async () => {
              const testCards = generateRandomHand();
              const start = performance.now();
              
              try {
                const response = await fetch('/api/v1/arrangement/suggest', {
                  method: 'POST',
                  headers: { 'Content-Type': 'application/json' },
                  body: JSON.stringify({ 
                    cards: testCards,
                    mode: 'heuristic'
                  })
                });
                
                if (!response.ok) {
                  throw new Error('HTTP ' + response.status + ': ' + response.statusText);
                }
                
                const data = await response.json();
                const latency = performance.now() - start;
                
                return {
                  iteration,
                  latency,
                  success: true,
                  responseTime: latency,
                  cards: testCards.length,
                  timestamp: new Date().toISOString()
                };
              } catch (error) {
                const latency = performance.now() - start;
                errors.push({ iteration, error: error.message, latency });
                return {
                  iteration,
                  latency,
                  success: false,
                  error: error.message,
                  timestamp: new Date().toISOString()
                };
              }
            })();
            
            promises.push(promise);
          }
          
          return await Promise.all(promises);
        }
        
        const batches = Math.ceil(iterations / concurrency);
        console.log('Starting load test: ' + iterations + ' requests, ' + concurrency + ' concurrent, ' + batches + ' batches');
        
        for (let batch = 0; batch < batches; batch++) {
          const batchResults = await processBatch(batch);
          results.push(...batchResults);
          console.log('Batch ' + (batch + 1) + '/' + batches + ' complete: ' + batchResults.length + ' requests');
        }
        
        const totalTime = performance.now() - startTime;
        const successful = results.filter(r => r.success).length;
        const failed = results.filter(r => !r.success).length;
        const latencies = results.filter(r => r.success).map(r => r.latency);
        const avgLatency = latencies.length > 0 ? latencies.reduce((a, b) => a + b, 0) / latencies.length : 0;
        const sortedLatencies = [...latencies].sort((a, b) => a - b);
        const p95Latency = sortedLatencies.length > 0 ? sortedLatencies[Math.floor(sortedLatencies.length * 0.95)] : 0;
        const p99Latency = sortedLatencies.length > 0 ? sortedLatencies[Math.floor(sortedLatencies.length * 0.99)] : 0;
        const minLatency = sortedLatencies.length > 0 ? Math.min(...sortedLatencies) : 0;
        const maxLatency = sortedLatencies.length > 0 ? Math.max(...sortedLatencies) : 0;
        const throughput = (successful / (totalTime / 1000)).toFixed(2);
        
        return {
          totalRequests: iterations,
          successful,
          failed,
          successRate: ((successful / iterations) * 100).toFixed(2) + '%',
          totalTime: totalTime.toFixed(2) + 'ms',
          avgLatency: avgLatency.toFixed(2) + 'ms',
          p95Latency: p95Latency.toFixed(2) + 'ms',
          p99Latency: p99Latency.toFixed(2) + 'ms',
          minLatency: minLatency.toFixed(2) + 'ms',
          maxLatency: maxLatency.toFixed(2) + 'ms',
          throughput: throughput + ' req/s',
          errors: errors.length > 0 ? errors : 'None'
        };
      }
    `;
    
    // Execute load test
    console.log('⚡ Executing load test (100 requests, 10 concurrent)...');
    const startTime = Date.now();
    
    const results = await page.evaluate(async (loadTestFn) => {
      // Evaluate the load test function
      eval(loadTestFn);
      
      // Run the load test
      return await loadTestBSXAPI(100, 10);
    }, loadTestFunction);
    
    const totalTime = Date.now() - startTime;
    
    // P1.D: Statistical validation
    console.log('📊 Validating load test results...');
    
    // Validate sample size (n≥100 per SOP v24.1)
    if (results.totalRequests < 100) {
      console.warn(`⚠️  Warning: Sample size (${results.totalRequests}) is below recommended minimum (100) for statistical validity`);
    }
    
    // Validate error rate (<5% threshold)
    const errorRate = (results.failed / results.totalRequests) * 100;
    if (errorRate >= 5) {
      console.warn(`⚠️  Warning: Error rate (${errorRate.toFixed(2)}%) exceeds threshold (5%)`);
    }
    
    // Validate success rate
    const successRate = (results.successful / results.totalRequests) * 100;
    if (successRate < 95) {
      console.warn(`⚠️  Warning: Success rate (${successRate.toFixed(2)}%) is below threshold (95%)`);
    }
    
    // Outlier detection (P95/P99 validation)
    // Note: Individual latencies not available in results summary, using calculated P95/P99
    if (results.p95Latency && results.p99Latency) {
      const p95 = parseFloat(results.p95Latency);
      const p99 = parseFloat(results.p99Latency);
      
      // Check for extreme outliers (P99 > 3x P95)
      if (p99 > 0 && p95 > 0 && p99 > p95 * 3) {
        console.warn(`⚠️  Warning: Extreme outliers detected (P99: ${p99.toFixed(2)}ms, P95: ${p95.toFixed(2)}ms). Results may be skewed.`);
      }
    }
    
    console.log('✅ Load test complete!');
    console.log(`📊 Results: ${results.successful}/${results.totalRequests} successful`);
    console.log(`⏱️  Total time: ${totalTime}ms`);
    console.log(`📈 Average latency: ${results.avgLatency}`);
    console.log(`📈 P95 latency: ${results.p95Latency}`);
    console.log(`📈 P99 latency: ${results.p99Latency}`);
    console.log(`📈 Throughput: ${results.throughput} req/s`);
    console.log(`📈 Success rate: ${results.successRate}`);
    if (results.failed > 0) {
      const errorRate = ((results.failed / results.totalRequests) * 100).toFixed(2);
      console.log(`📈 Error rate: ${errorRate}%`);
    }
    
    // Stop tracing and collect trace data
    console.log('📊 Stopping performance trace...');
    
    let traceBuffer;
    try {
      traceBuffer = await new Promise((resolve, reject) => {
        const traceChunks = [];
        let timeoutId;
        
        // Set timeout for trace collection (30 seconds)
        timeoutId = setTimeout(() => {
          reject(new Error('Trace collection timeout after 30 seconds'));
        }, 30000);
        
        client.on('Tracing.dataCollected', (chunk) => {
          traceChunks.push(chunk);
        });
        
        client.on('Tracing.tracingComplete', () => {
          clearTimeout(timeoutId);
          resolve(traceChunks);
        });
        
        client.on('error', (error) => {
          clearTimeout(timeoutId);
          reject(new Error(`CDP error: ${error.message}`));
        });
        
        client.send('Tracing.end').catch((error) => {
          clearTimeout(timeoutId);
          reject(new Error(`Failed to stop tracing: ${error.message}`));
        });
      });
      
      // Validate trace data was collected
      if (!traceBuffer || traceBuffer.length === 0) {
        throw new Error('No trace data collected - trace buffer is empty');
      }
      
      // Validate trace event count (P1.B: Enhanced trace validation)
      const totalEvents = traceBuffer.reduce((count, chunk) => {
        return count + (Array.isArray(chunk) ? chunk.length : (chunk && chunk.length ? chunk.length : 1));
      }, 0);
      
      if (totalEvents < 10) {
        console.warn(`⚠️  Warning: Low trace event count (${totalEvents} events). Trace may be incomplete.`);
      }
      
      console.log(`✅ Trace collection complete: ${traceBuffer.length} chunks collected, ${totalEvents} total events`);
    } catch (error) {
      console.error('❌ Failed to collect trace data:', error.message);
      throw new Error(`Trace collection failed: ${error.message}`);
    }
    
    // Save trace data for analysis
    const traceDir = path.join(__dirname, '..', 'performance-traces');
    
    try {
      if (!fs.existsSync(traceDir)) {
        fs.mkdirSync(traceDir, { recursive: true });
      }
      
      const traceFile = path.join(
        traceDir,
        `trace-task-552-${Date.now()}.json`
      );
      
      // Validate results before saving
      if (!results || typeof results !== 'object') {
        throw new Error('Invalid load test results - results is not an object');
      }
      
      if (typeof results.totalRequests !== 'number' || results.totalRequests === 0) {
        throw new Error('Invalid load test results - totalRequests is invalid');
      }
      
      // P1.B: Enhanced trace validation - validate file structure
      if (!traceBuffer || !Array.isArray(traceBuffer)) {
        throw new Error('Invalid trace buffer - must be an array');
      }
      
      // P1.D: Statistical validation - validate sample size
      if (results.totalRequests < 100) {
        console.warn('⚠️  Warning: Sample size below recommended minimum (100) for statistical validity');
      }
      
      // P1.D: Statistical validation - validate error rate
      const errorRate = (results.failed / results.totalRequests) * 100;
      if (errorRate >= 5) {
        console.warn(`⚠️  Warning: Error rate (${errorRate.toFixed(2)}%) exceeds threshold (5%)`);
      }
      
      const traceData = {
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
      };
      
      fs.writeFileSync(traceFile, JSON.stringify(traceData, null, 2));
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
      console.error('❌ Failed to save trace data:', error.message);
      throw new Error(`Failed to save trace: ${error.message}`);
    }
    
  } catch (error) {
    console.error('❌ Error during load test:', error.message);
    console.error('Stack trace:', error.stack);
    
    // Ensure browser is closed even on error
    if (browser) {
      try {
        await browser.close();
      } catch (closeError) {
        console.error('⚠️  Failed to close browser:', closeError.message);
      }
    }
    
    throw error;
  } finally {
    // Ensure browser is always closed
    if (browser) {
      try {
        await browser.close();
      } catch (closeError) {
        console.error('⚠️  Failed to close browser in finally block:', closeError.message);
      }
    }
  }
}

// Run if executed directly
if (import.meta.url === `file://${process.argv[1]}`) {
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

export { automatedLoadTest };

