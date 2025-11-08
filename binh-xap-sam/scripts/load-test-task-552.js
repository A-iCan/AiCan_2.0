// Load Test Script for BSX API - Task #552
// Run in Chrome DevTools Console at https://binh-xap-sam.vercel.app
// Correlation ID: cursor-1-task-552-load-test-20251107T105600Z

async function loadTestBSXAPI(iterations = 100, concurrency = 10) {
  const results = [];
  const errors = [];
  const startTime = performance.now();
  
  // Generate random hand (13 cards)
  function generateRandomHand() {
    const ranks = ['A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K'];
    const suits = ['S', 'H', 'C', 'D'];
    const cards = [];
    const used = new Set();
    
    while (cards.length < 13) {
      const rank = ranks[Math.floor(Math.random() * ranks.length)];
      const suit = suits[Math.floor(Math.random() * suits.length)];
      const card = `${rank}${suit}`;
      
      if (!used.has(card)) {
        used.add(card);
        cards.push(card);
      }
    }
    
    return cards;
  }
  
  // Process requests in batches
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
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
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
  
  // Run all batches
  const batches = Math.ceil(iterations / concurrency);
  console.log(`🚀 Starting load test: ${iterations} requests, ${concurrency} concurrent, ${batches} batches`);
  console.log(`📊 Target: Task #552 - API Load Testing`);
  console.log(`⏱️  Start time: ${new Date().toISOString()}`);
  
  for (let batch = 0; batch < batches; batch++) {
    const batchResults = await processBatch(batch);
    results.push(...batchResults);
    const progress = ((batch + 1) / batches * 100).toFixed(1);
    console.log(`📈 Batch ${batch + 1}/${batches} complete (${progress}%): ${batchResults.length} requests`);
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
  
  const summary = {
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
  
  console.log('\n✅ Load Test Complete!');
  console.log('📊 Results Summary:');
  console.table(summary);
  
  // Store results globally for Performance Trace AI analysis
  window.loadTestResults = {
    summary,
    results,
    errors,
    timestamp: new Date().toISOString(),
    correlationId: 'cursor-1-task-552-load-test-20251107T105600Z'
  };
  
  console.log('\n💡 Next Steps:');
  console.log('1. Go to Performance panel');
  console.log('2. Click "Chat with Gemini"');
  console.log('3. Ask: "Analyze this performance trace from 100 API requests. What are the bottlenecks?"');
  console.log('\n📋 Results stored in window.loadTestResults');
  
  return summary;
}

// Export for use
console.log('✅ Load test function ready!');
console.log('🚀 Run: await loadTestBSXAPI(100, 10)');
console.log('📊 Or customize: await loadTestBSXAPI(iterations, concurrency)');

