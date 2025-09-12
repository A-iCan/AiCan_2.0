#!/usr/bin/env node
/**
 * S² Research Hub - Stateless Microservice
 * Port 9014 - Following enterprise DevOps patterns
 * Handles research tasks, benchmarking, and data collection
 */

const http = require('http');
const url = require('url');

// Service state
const metrics = { 
  requests: 0, 
  errors: 0, 
  start: Date.now(), 
  responseTimes: [],
  researchTasks: [],
  benchmarkResults: new Map()
};
const PORT = process.env.S2_RESEARCH_PORT || 9014;

// Benchmark task runner (simulated)
function runBenchmark(type) {
  const benchmarks = {
    'api-latency': () => ({ avg: Math.random() * 50 + 10, p95: Math.random() * 100 + 50 }),
    'memory-usage': () => ({ heap: process.memoryUsage().heapUsed, rss: process.memoryUsage().rss }),
    'throughput': () => ({ rps: Math.random() * 1000 + 100, concurrent: Math.random() * 50 + 10 }),
    'error-rate': () => ({ rate: Math.random() * 5, total: Math.floor(Math.random() * 100) })
  };
  
  return benchmarks[type] ? benchmarks[type]() : { error: 'Unknown benchmark type' };
}

// Response helper
function respond(res, code, data, startTime) {
  const responseTime = Date.now() - startTime;
  metrics.responseTimes.push(responseTime);
  if (metrics.responseTimes.length > 1000) metrics.responseTimes.shift();
  
  res.writeHead(code, { 
    'Content-Type': 'application/json',
    'Access-Control-Allow-Origin': '*',
    'X-Response-Time': `${responseTime}ms`,
    'X-Service': 'S2-Research-Hub'
  });
  res.end(JSON.stringify(data, null, 2));
}

// Golden signals for research hub
function calculateMetrics() {
  const uptime = Date.now() - metrics.start;
  const sorted = metrics.responseTimes.slice().sort((a,b) => a - b);
  const p95 = sorted[Math.floor(sorted.length * 0.95)] || 0;
  const errorRate = metrics.requests > 0 ? (metrics.errors / metrics.requests) * 100 : 0;
  const throughput = uptime > 0 ? (metrics.requests / (uptime / 1000)) : 0;
  
  return { uptime, p95, errorRate, throughput };
}

// Request handler
const server = http.createServer(async (req, res) => {
  const startTime = Date.now();
  metrics.requests++;
  
  const parsed = url.parse(req.url, true);
  const method = req.method;
  const pathname = parsed.pathname;
  
  try {
    // Health check endpoint
    if (method === 'GET' && pathname === '/health') {
      const stats = calculateMetrics();
      
      const health = {
        status: 'healthy',
        timestamp: new Date().toISOString(),
        service: 'S2-Research-Hub',
        version: '1.0.0',
        uptime_ms: stats.uptime,
        metrics: {
          total_requests: metrics.requests,
          total_errors: metrics.errors,
          error_rate_percent: Math.round(stats.errorRate * 100) / 100,
          latency_p95_ms: stats.p95,
          throughput_rps: Math.round(stats.throughput * 100) / 100,
          research_tasks_completed: metrics.researchTasks.length,
          benchmark_results_cached: metrics.benchmarkResults.size
        },
        capabilities: [
          'research-task-execution',
          'benchmark-collection',
          'data-analysis',
          'metrics-aggregation'
        ],
        dependencies: {
          'external-apis': 'simulated',
          'data-sources': 'in-memory'
        }
      };
      
      return respond(res, 200, health, startTime);
    }
    
    // Metrics endpoint
    if (method === 'GET' && pathname === '/metrics') {
      const stats = calculateMetrics();
      
      const metricsData = {
        timestamp: new Date().toISOString(),
        http_requests_total: metrics.requests,
        http_errors_total: metrics.errors,
        http_error_rate: stats.errorRate,
        http_latency_p95: stats.p95,
        http_throughput_rps: stats.throughput,
        uptime_seconds: Math.floor(stats.uptime / 1000),
        research_tasks_total: metrics.researchTasks.length,
        benchmark_cache_size: metrics.benchmarkResults.size,
        memory_usage: process.memoryUsage()
      };
      
      return respond(res, 200, metricsData, startTime);
    }
    
    // Research task endpoint
    if (method === 'POST' && pathname === '/research') {
      let body = '';
      req.on('data', chunk => body += chunk);
      req.on('end', () => {
        try {
          const task = JSON.parse(body || '{}');
          const taskId = `research-${Date.now()}`;
          
          // Simulate research processing
          const result = {
            task_id: taskId,
            query: task.query || 'undefined',
            type: task.type || 'general',
            status: 'completed',
            timestamp: new Date().toISOString(),
            results: {
              summary: `Research completed for: ${task.query}`,
              confidence: Math.random() * 0.5 + 0.5, // 0.5-1.0
              sources: Math.floor(Math.random() * 10) + 1,
              processing_time_ms: Math.random() * 2000 + 500
            }
          };
          
          metrics.researchTasks.push(result);
          
          return respond(res, 200, {
            success: true,
            task: result,
            total_tasks: metrics.researchTasks.length
          }, startTime);
          
        } catch (error) {
          metrics.errors++;
          return respond(res, 400, {
            error: 'Invalid research request',
            message: error.message
          }, startTime);
        }
      });
      return;
    }
    
    // Benchmark endpoint
    if (method === 'POST' && pathname === '/benchmark') {
      let body = '';
      req.on('data', chunk => body += chunk);
      req.on('end', () => {
        try {
          const request = JSON.parse(body || '{}');
          const benchmarkType = request.type || 'api-latency';
          
          const result = runBenchmark(benchmarkType);
          const benchmarkId = `benchmark-${Date.now()}`;
          
          const benchmark = {
            benchmark_id: benchmarkId,
            type: benchmarkType,
            timestamp: new Date().toISOString(),
            results: result,
            metadata: {
              node_version: process.version,
              platform: process.platform,
              arch: process.arch
            }
          };
          
          metrics.benchmarkResults.set(benchmarkId, benchmark);
          
          return respond(res, 200, {
            success: true,
            benchmark,
            total_benchmarks: metrics.benchmarkResults.size
          }, startTime);
          
        } catch (error) {
          metrics.errors++;
          return respond(res, 400, {
            error: 'Invalid benchmark request',
            message: error.message
          }, startTime);
        }
      });
      return;
    }
    
    // Get benchmark results
    if (method === 'GET' && pathname === '/benchmarks') {
      const benchmarks = Array.from(metrics.benchmarkResults.values()).slice(-20); // Last 20
      
      return respond(res, 200, {
        total_benchmarks: metrics.benchmarkResults.size,
        recent_benchmarks: benchmarks,
        types_available: ['api-latency', 'memory-usage', 'throughput', 'error-rate']
      }, startTime);
    }
    
    // Get research tasks
    if (method === 'GET' && pathname === '/tasks') {
      const recentTasks = metrics.researchTasks.slice(-10); // Last 10 tasks
      
      return respond(res, 200, {
        total_tasks: metrics.researchTasks.length,
        recent_tasks: recentTasks,
        average_confidence: metrics.researchTasks.length > 0 
          ? metrics.researchTasks.reduce((sum, t) => sum + t.results.confidence, 0) / metrics.researchTasks.length
          : 0
      }, startTime);
    }
    
    // Service info endpoint
    if (method === 'GET' && pathname === '/info') {
      return respond(res, 200, {
        service: 'S2-Research-Hub',
        version: '1.0.0',
        description: 'Stateless microservice for research tasks and benchmarking',
        endpoints: [
          'GET /health',
          'GET /metrics', 
          'GET /info',
          'POST /research',
          'POST /benchmark',
          'GET /benchmarks',
          'GET /tasks'
        ],
        features: [
          'Research task execution',
          'Performance benchmarking',
          'Metrics collection',
          'Stateless operation'
        ]
      }, startTime);
    }
    
    // 404 handler
    metrics.errors++;
    respond(res, 404, {
      error: 'not found',
      path: pathname,
      method: method,
      service: 'S2-Research-Hub',
      available_endpoints: [
        'GET /health',
        'GET /metrics',
        'GET /info', 
        'POST /research',
        'POST /benchmark',
        'GET /benchmarks',
        'GET /tasks'
      ]
    }, startTime);
    
  } catch (error) {
    metrics.errors++;
    respond(res, 500, {
      error: 'internal server error',
      message: error.message,
      service: 'S2-Research-Hub',
      timestamp: new Date().toISOString()
    }, startTime);
  }
});

// Scheduled benchmark tasks (every 5 minutes)
setInterval(() => {
  const autoTypes = ['memory-usage', 'throughput'];
  const randomType = autoTypes[Math.floor(Math.random() * autoTypes.length)];
  
  const result = runBenchmark(randomType);
  const benchmarkId = `auto-${Date.now()}`;
  
  metrics.benchmarkResults.set(benchmarkId, {
    benchmark_id: benchmarkId,
    type: randomType,
    timestamp: new Date().toISOString(),
    results: result,
    automated: true
  });
  
  console.log(`🔄 Automated ${randomType} benchmark completed: ${benchmarkId}`);
  
  // Cleanup old benchmarks (keep last 100)
  if (metrics.benchmarkResults.size > 100) {
    const keys = Array.from(metrics.benchmarkResults.keys());
    const toDelete = keys.slice(0, keys.length - 100);
    toDelete.forEach(key => metrics.benchmarkResults.delete(key));
  }
  
}, 300000); // 5 minutes

// Graceful shutdown
function gracefulShutdown(signal) {
  console.log(`📡 Research Hub received ${signal}. Shutting down...`);
  
  server.close(() => {
    console.log('✅ Research Hub HTTP server closed');
    console.log(`📊 Final stats: ${metrics.requests} requests, ${metrics.researchTasks.length} tasks, ${metrics.benchmarkResults.size} benchmarks`);
    process.exit(0);
  });
  
  setTimeout(() => {
    console.log('⚠️  Research Hub forcing shutdown');
    process.exit(1);
  }, 5000);
}

process.on('SIGTERM', () => gracefulShutdown('SIGTERM'));
process.on('SIGINT', () => gracefulShutdown('SIGINT'));

// Start server
server.listen(PORT, () => {
  console.log(`🧪 S² Research Hub running on port ${PORT}`);
  console.log(`📊 Health: http://localhost:${PORT}/health`);
  console.log(`📈 Metrics: http://localhost:${PORT}/metrics`);
  console.log(`🔍 Info: http://localhost:${PORT}/info`);
  console.log(`📝 Research: POST http://localhost:${PORT}/research`);
  console.log(`⚡ Benchmark: POST http://localhost:${PORT}/benchmark`);
  console.log(`📋 Tasks: http://localhost:${PORT}/tasks`);
  console.log(`🎯 Benchmarks: http://localhost:${PORT}/benchmarks`);
  console.log(`🔄 Automated benchmarks every 5 minutes`);
});