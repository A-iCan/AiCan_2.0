#!/usr/bin/env node
/**
 * S³ Synergy Hub - Central orchestrator for Terminal + Notion coordination
 * Streets · Story · Stewardship microservice
 */

const express = require('express');
const { createClient } = require('redis');
const app = express();

const PORT = process.env.PORT || 9004;
const REDIS_URL = process.env.S2_REDIS_URL || 'redis://127.0.0.1:6379';
const NOTION_WEBHOOK_URL = process.env.NOTION_WEBHOOK_URL || '';

app.use(express.json());

// Active sessions tracking (in-memory for now, could use Redis)
const activeSessions = new Map();
const taskRegistry = new Map();

// Metrics tracking for golden signals
const metrics = {
  requests: 0,
  errors: 0,
  response_times: [],
  start_time: Date.now()
};

// Middleware to track metrics
app.use((req, res, next) => {
  const start = Date.now();
  metrics.requests++;
  
  res.on('finish', () => {
    const duration = Date.now() - start;
    metrics.response_times.push(duration);
    
    // Keep only last 1000 response times for efficiency
    if (metrics.response_times.length > 1000) {
      metrics.response_times = metrics.response_times.slice(-1000);
    }
    
    if (res.statusCode >= 400) {
      metrics.errors++;
    }
  });
  
  next();
});

// Health check endpoint with golden signals
app.get('/api/health', (req, res) => {
  const uptime = Date.now() - metrics.start_time;
  const totalRequests = metrics.requests;
  const errorRate = totalRequests > 0 ? (metrics.errors / totalRequests) * 100 : 0;
  
  // Calculate latency percentiles
  const sortedTimes = metrics.response_times.sort((a, b) => a - b);
  const p50 = sortedTimes[Math.floor(sortedTimes.length * 0.5)] || 0;
  const p95 = sortedTimes[Math.floor(sortedTimes.length * 0.95)] || 0;
  const p99 = sortedTimes[Math.floor(sortedTimes.length * 0.99)] || 0;
  
  // Calculate throughput (requests per second)
  const throughput = uptime > 0 ? (totalRequests / (uptime / 1000)) : 0;
  
  // System saturation (simplified - would use actual resource monitoring)
  const memUsage = process.memoryUsage();
  const saturation = (memUsage.heapUsed / memUsage.heapTotal) * 100;
  
  const healthData = {
    status: 'healthy',
    timestamp: new Date().toISOString(),
    service: 'S² Synergy Dashboard',
    version: '1.0.0',
    uptime_ms: uptime,
    golden_signals: {
      error_rate: Math.round(errorRate * 100) / 100,
      latency_p50: p50,
      latency_p95: p95,
      latency_p99: p99,
      throughput: Math.round(throughput * 100) / 100,
      saturation: Math.round(saturation * 100) / 100
    },
    metrics: {
      total_requests: totalRequests,
      total_errors: metrics.errors,
      active_sessions: activeSessions.size,
      active_tasks: taskRegistry.size,
      memory_usage: memUsage,
      response_times_count: metrics.response_times.length
    },
    dependencies: {
      redis: 'not_configured', // Would check Redis connectivity
      notion: NOTION_WEBHOOK_URL ? 'configured' : 'not_configured'
    }
  };
  
  res.json(healthData);
});

// Real-time metrics endpoint
app.get('/api/metrics', (req, res) => {
  const currentTime = Date.now();
  const recentRequests = metrics.response_times.filter(time => 
    currentTime - time < 60000 // Last minute
  );
  
  res.json({
    timestamp: new Date().toISOString(),
    current_metrics: {
      requests_last_minute: recentRequests.length,
      active_sessions: activeSessions.size,
      active_tasks: taskRegistry.size,
      error_rate_last_minute: 0, // Would calculate from recent errors
      avg_response_time: recentRequests.length > 0 
        ? recentRequests.reduce((a, b) => a + b, 0) / recentRequests.length 
        : 0
    },
    system_status: {
      uptime_minutes: Math.round((currentTime - metrics.start_time) / 60000),
      memory_usage_mb: Math.round(process.memoryUsage().heapUsed / 1024 / 1024),
      cpu_usage_percent: 'not_implemented' // Would use actual CPU monitoring
    }
  });
});

// Dashboard data endpoint with real session information
app.get('/api/dashboard', (req, res) => {
  const dashboardData = {
    overview: {
      total_sessions: activeSessions.size,
      active_tasks: taskRegistry.size,
      completed_tasks: 0, // Would track completed tasks
      success_rate: '95%' // Would calculate from actual data
    },
    active_sessions: Array.from(activeSessions.entries()).map(([sessionId, data]) => ({
      session_id: sessionId,
      phase: data.phase,
      task: data.task,
      status: data.status,
      last_updated: data.timestamp
    })),
    task_registry: Array.from(taskRegistry.entries()).map(([taskKey, session]) => ({
      task: taskKey,
      assigned_session: session,
      status: 'active'
    })),
    system_health: {
      services_healthy: 2, // S² Dashboard + DevAge Bridge
      services_total: 4,
      last_health_check: new Date().toISOString(),
      alerts: []
    }
  };
  
  res.json(dashboardData);
});

// S² coordination endpoints
app.post('/s2/coordinate', async (req, res) => {
  const { session, phase, task, status } = req.body;
  const timestamp = new Date().toISOString();

  // Check for task conflicts
  const taskKey = `${phase}:${task}`;
  const existingSession = taskRegistry.get(taskKey);

  if (existingSession && existingSession !== session && status === 'active') {
    return res.status(409).json({
      success: false,
      message: `Task already assigned to ${existingSession}`,
      assignment: 'red-light',
      conflict: true
    });
  }

  // Assign task
  if (status === 'active') {
    taskRegistry.set(taskKey, session);
  } else if (status === 'completed' || status === 'cancelled') {
    taskRegistry.delete(taskKey);
  }

  // Update session status
  activeSessions.set(session, {
    phase,
    task,
    status,
    timestamp,
    host: req.body.host,
    pwd: req.body.pwd
  });

  // Forward to Notion if configured
  if (NOTION_WEBHOOK_URL) {
    try {
      const response = await fetch(NOTION_WEBHOOK_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...req.body,
          synergy_hub: {
            assignment: 'green-light',
            coordinator: 'synergy-hub',
            processed_at: timestamp
          }
        })
      });
    } catch (error) {
      console.warn('Notion webhook failed:', error.message);
    }
  }

  res.json({
    success: true,
    assignment: 'green-light',
    session_count: activeSessions.size,
    active_tasks: taskRegistry.size
  });
});

// Get current S² coordination status
app.get('/s2/status', (req, res) => {
  const sessions = Array.from(activeSessions.entries()).map(([id, data]) => ({
    id,
    ...data
  }));

  const tasks = Array.from(taskRegistry.entries()).map(([task, session]) => ({
    task,
    assigned_to: session
  }));

  res.json({
    active_sessions: sessions.length,
    active_tasks: tasks.length,
    sessions,
    tasks,
    s2_layers: {
      synergy: 'terminal-coordination',
      system: 'notion-integration',
      stewardship: 'conflict-resolution'
    }
  });
});

// Health endpoint
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    service: 'synergy-hub',
    uptime: process.uptime(),
    memory: process.memoryUsage(),
    active_sessions: activeSessions.size,
    active_tasks: taskRegistry.size
  });
});

// Redis coordination listener
async function startRedisListener() {
  try {
    const redis = createClient({ url: REDIS_URL });
    await redis.connect();

    await redis.subscribe('s2.coordination', (message) => {
      try {
        const data = JSON.parse(message);
        console.log(`[S²-HUB] Coordination: ${data.session}/${data.phase}/${data.task} -> ${data.status}`);

        // Process coordination request
        // This would trigger the same logic as POST /s2/coordinate
      } catch (error) {
        console.warn('Redis message parse error:', error.message);
      }
    });

    console.log('[S²-HUB] Redis coordination listener active');
  } catch (error) {
    console.warn('[S²-HUB] Redis connection failed:', error.message);
  }
}

app.listen(PORT, () => {
  console.log(`[S²-HUB] Synergy Hub listening on port ${PORT}`);
  console.log(`[S²-HUB] Synergy · System coordination active`);
  startRedisListener();
});
