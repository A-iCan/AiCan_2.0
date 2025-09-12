const express = require('express');
const crypto = require('crypto');
const uuidv4 = () => crypto.randomUUID();
const app = express();
const PORT = process.env.PORT || 9005;

// Middleware
app.use(express.json({ limit: '10mb' }));
app.use((req, res, next) => {
  req.trace_id = req.headers['x-trace-id'] || uuidv4();
  req.start_time = Date.now();
  res.setHeader('X-Trace-ID', req.trace_id);
  next();
});

// State management for orchestration
const state = {
  tasks: new Map(),
  orchestrators: {
    research: { status: 'online', active_tasks: 0, queue_depth: 0 },
    creative: { status: 'online', active_tasks: 0, queue_depth: 0 },
    dev: { status: 'online', active_tasks: 0, queue_depth: 0 },
    qa: { status: 'online', active_tasks: 0, queue_depth: 0 },
    ops: { status: 'online', active_tasks: 0, queue_depth: 0 }
  },
  communications: {
    closed_loop: new Map(),
    cursor_events: new Map(),
    terminal_events: new Map(),
    claude_code_events: new Map(),
    relay_communications: new Map()
  }
};

// Metrics tracking
const metrics = {
  requests: 0,
  errors: 0,
  tasks_completed: 0,
  total_latency: 0,
  communication_events: 0,
  closed_loop_cycles: 0,
  synergy_score: 100
};

// Request logging middleware
app.use((req, res, next) => {
  metrics.requests++;
  res.on('finish', () => {
    const latency = Date.now() - req.start_time;
    metrics.total_latency += latency;
    if (res.statusCode >= 400) {
      metrics.errors++;
    }
    console.log(JSON.stringify({
      timestamp: new Date().toISOString(),
      method: req.method,
      path: req.path,
      status: res.statusCode,
      latency_ms: latency,
      trace_id: req.trace_id
    }));
  });
  next();
});

// API Endpoints implementing OpenAPI specification

// POST /api/research
app.post('/api/research', async (req, res) => {
  try {
    const { query, domains = ['market'], depth = 'deep' } = req.body;
    
    if (!query) {
      return res.status(400).json({
        error: 'Missing required field: query',
        trace_id: req.trace_id
      });
    }

    const task_id = uuidv4();
    const task = {
      id: task_id,
      type: 'research',
      status: 'accepted',
      query,
      domains,
      depth,
      trace_id: req.trace_id,
      created_at: new Date().toISOString(),
      estimated_duration: depth === 'comprehensive' ? 15 : depth === 'deep' ? 8 : 3
    };

    state.tasks.set(task_id, task);
    state.orchestrators.research.queue_depth++;

    // Simulate research processing (replace with actual LLM calls)
    setTimeout(() => {
      const findings = [
        `Market analysis completed for: ${query}`,
        `Key insights identified across ${domains.length} domain(s)`,
        `Risk assessment: Low to moderate based on current market conditions`
      ];

      state.tasks.set(task_id, {
        ...task,
        status: 'completed',
        findings,
        completed_at: new Date().toISOString()
      });
      
      state.orchestrators.research.queue_depth--;
      metrics.tasks_completed++;
    }, 2000); // 2s simulation delay

    res.status(202).json({
      task_id,
      status: 'accepted',
      estimated_duration_minutes: task.estimated_duration,
      trace_id: req.trace_id,
      cost_estimate_usd: domains.length * 0.25
    });

  } catch (error) {
    console.error('Research API error:', error);
    res.status(500).json({
      error: 'Internal server error',
      trace_id: req.trace_id
    });
  }
});

// POST /api/communications/closed-loop - Handle closed loop communication
app.post('/api/communications/closed-loop', async (req, res) => {
  try {
    const { source, target, event_type, payload, trace_id } = req.body;
    
    if (!source || !target || !event_type) {
      return res.status(400).json({
        error: 'Missing required fields: source, target, event_type',
        trace_id: req.trace_id
      });
    }

    const loop_id = uuidv4();
    const loop_event = {
      id: loop_id,
      source,
      target,
      event_type,
      payload,
      trace_id: trace_id || req.trace_id,
      created_at: new Date().toISOString(),
      status: 'active',
      ack_received: false
    };

    state.communications.closed_loop.set(loop_id, loop_event);
    metrics.communication_events++;
    
    console.log(JSON.stringify({
      timestamp: new Date().toISOString(),
      event: 'closed_loop_initiated',
      loop_id,
      source,
      target,
      event_type,
      trace_id: loop_event.trace_id
    }));

    res.status(202).json({
      loop_id,
      status: 'initiated',
      trace_id: loop_event.trace_id,
      expected_ack_timeout: '60s'
    });

  } catch (error) {
    console.error('Closed loop communication error:', error);
    res.status(500).json({
      error: 'Internal server error',
      trace_id: req.trace_id
    });
  }
});

// POST /api/communications/ack - Handle acknowledgments
app.post('/api/communications/ack', async (req, res) => {
  try {
    const { loop_id, response_payload } = req.body;
    
    if (!loop_id) {
      return res.status(400).json({
        error: 'Missing required field: loop_id',
        trace_id: req.trace_id
      });
    }

    const loop_event = state.communications.closed_loop.get(loop_id);
    if (!loop_event) {
      return res.status(404).json({
        error: 'Loop event not found',
        trace_id: req.trace_id
      });
    }

    loop_event.ack_received = true;
    loop_event.status = 'completed';
    loop_event.response_payload = response_payload;
    loop_event.completed_at = new Date().toISOString();
    
    metrics.closed_loop_cycles++;
    
    console.log(JSON.stringify({
      timestamp: new Date().toISOString(),
      event: 'closed_loop_completed',
      loop_id,
      source: loop_event.source,
      target: loop_event.target,
      trace_id: loop_event.trace_id,
      duration_ms: Date.parse(loop_event.completed_at) - Date.parse(loop_event.created_at)
    }));

    res.status(200).json({
      loop_id,
      status: 'acknowledged',
      trace_id: loop_event.trace_id
    });

  } catch (error) {
    console.error('ACK processing error:', error);
    res.status(500).json({
      error: 'Internal server error',
      trace_id: req.trace_id
    });
  }
});

// POST /api/communications/cursor - Handle Cursor events
app.post('/api/communications/cursor', async (req, res) => {
  try {
    const { action, file_path, content, trace_id } = req.body;
    
    const cursor_id = uuidv4();
    const cursor_event = {
      id: cursor_id,
      action,
      file_path,
      content,
      trace_id: trace_id || req.trace_id,
      created_at: new Date().toISOString()
    };

    state.communications.cursor_events.set(cursor_id, cursor_event);
    metrics.communication_events++;

    console.log(JSON.stringify({
      timestamp: new Date().toISOString(),
      event: 'cursor_action',
      cursor_id,
      action,
      file_path,
      trace_id: cursor_event.trace_id
    }));

    res.status(202).json({
      cursor_id,
      status: 'recorded',
      trace_id: cursor_event.trace_id
    });

  } catch (error) {
    console.error('Cursor communication error:', error);
    res.status(500).json({
      error: 'Internal server error',
      trace_id: req.trace_id
    });
  }
});

// POST /api/communications/terminal - Handle Terminal events  
app.post('/api/communications/terminal', async (req, res) => {
  try {
    const { command, output, exit_code, trace_id } = req.body;
    
    const terminal_id = uuidv4();
    const terminal_event = {
      id: terminal_id,
      command,
      output,
      exit_code,
      trace_id: trace_id || req.trace_id,
      created_at: new Date().toISOString()
    };

    state.communications.terminal_events.set(terminal_id, terminal_event);
    metrics.communication_events++;

    console.log(JSON.stringify({
      timestamp: new Date().toISOString(),
      event: 'terminal_command',
      terminal_id,
      command,
      exit_code,
      trace_id: terminal_event.trace_id
    }));

    res.status(202).json({
      terminal_id,
      status: 'recorded',
      trace_id: terminal_event.trace_id
    });

  } catch (error) {
    console.error('Terminal communication error:', error);
    res.status(500).json({
      error: 'Internal server error',
      trace_id: req.trace_id
    });
  }
});

// POST /api/blueprint
app.post('/api/blueprint', async (req, res) => {
  try {
    const { concept, target_persona, research_context } = req.body;
    
    if (!concept || !target_persona) {
      return res.status(400).json({
        error: 'Missing required fields: concept, target_persona',
        trace_id: req.trace_id
      });
    }

    const task_id = uuidv4();
    const task = {
      id: task_id,
      type: 'blueprint',
      status: 'accepted',
      concept,
      target_persona,
      research_context,
      trace_id: req.trace_id,
      created_at: new Date().toISOString(),
      estimated_duration: 12
    };

    state.tasks.set(task_id, task);
    state.orchestrators.creative.queue_depth++;

    // Simulate blueprint generation
    setTimeout(() => {
      const blueprint = {
        user_flows: [
          'User discovers product through targeted search',
          'User evaluates key features and benefits',
          'User completes onboarding and initial setup'
        ],
        ux_copy: `Empowering ${target_persona} with ${concept} - intuitive, powerful, essential.`,
        acceptance_criteria: [
          'User can complete primary workflow in <30 seconds',
          'Key value proposition is clear within 5 seconds',
          'Conversion rate >15% from landing to signup'
        ]
      };

      state.tasks.set(task_id, {
        ...task,
        status: 'completed',
        blueprint,
        completed_at: new Date().toISOString()
      });
      
      state.orchestrators.creative.queue_depth--;
      metrics.tasks_completed++;
    }, 3000);

    res.status(202).json({
      task_id,
      status: 'accepted',
      estimated_duration_minutes: task.estimated_duration,
      trace_id: req.trace_id,
      cost_estimate_usd: 1.50
    });

  } catch (error) {
    console.error('Blueprint API error:', error);
    res.status(500).json({
      error: 'Internal server error',
      trace_id: req.trace_id
    });
  }
});

// POST /api/prototype
app.post('/api/prototype', async (req, res) => {
  try {
    const { blueprint_id, tech_stack } = req.body;
    
    if (!blueprint_id) {
      return res.status(400).json({
        error: 'Missing required field: blueprint_id',
        trace_id: req.trace_id
      });
    }

    const task_id = uuidv4();
    const task = {
      id: task_id,
      type: 'prototype',
      status: 'accepted',
      blueprint_id,
      tech_stack: tech_stack || { frontend: 'react', backend: 'node', database: 'postgres' },
      trace_id: req.trace_id,
      created_at: new Date().toISOString(),
      estimated_duration: 20
    };

    state.tasks.set(task_id, task);
    state.orchestrators.dev.queue_depth++;

    // Simulate prototype build
    setTimeout(() => {
      const prototype = {
        repo_url: `https://github.com/aican/${task_id}`,
        endpoints: ['/api/health', '/api/auth', '/api/data'],
        smoke_results: {
          build_status: 'passed',
          test_coverage: 87.5,
          security_scan: 'clean',
          performance_score: 94
        }
      };

      state.tasks.set(task_id, {
        ...task,
        status: 'completed',
        prototype,
        completed_at: new Date().toISOString()
      });
      
      state.orchestrators.dev.queue_depth--;
      metrics.tasks_completed++;
    }, 5000);

    res.status(202).json({
      task_id,
      status: 'accepted',
      estimated_duration_minutes: task.estimated_duration,
      trace_id: req.trace_id,
      cost_estimate_usd: 3.75
    });

  } catch (error) {
    console.error('Prototype API error:', error);
    res.status(500).json({
      error: 'Internal server error',
      trace_id: req.trace_id
    });
  }
});

// POST /api/evals/run
app.post('/api/evals/run', async (req, res) => {
  try {
    const { artifact_id, eval_types = ['functional'], quality_threshold = 85 } = req.body;
    
    if (!artifact_id) {
      return res.status(400).json({
        error: 'Missing required field: artifact_id',
        trace_id: req.trace_id
      });
    }

    const task_id = uuidv4();
    state.orchestrators.qa.queue_depth++;

    // Simulate evaluation execution
    setTimeout(() => {
      const results = {
        pass_k: Math.random() * 0.2 + 0.8, // 80-100%
        p50_latency: Math.random() * 500 + 200, // 200-700ms
        p95_latency: Math.random() * 1000 + 800, // 800-1800ms
        error_rate: Math.random() * 0.05, // 0-5%
        quality_score: Math.random() * 15 + 85 // 85-100
      };

      const passed = results.quality_score >= quality_threshold;

      state.orchestrators.qa.queue_depth--;
      metrics.tasks_completed++;

      res.json({
        task_id,
        status: passed ? 'passed' : 'failed',
        quality_score: Math.round(results.quality_score * 100) / 100,
        results,
        trace_id: req.trace_id
      });
    }, 4000);

    res.status(202).json({
      task_id,
      status: 'accepted',
      estimated_duration_minutes: 6,
      trace_id: req.trace_id,
      cost_estimate_usd: eval_types.length * 0.50
    });

  } catch (error) {
    console.error('Evaluation API error:', error);
    res.status(500).json({
      error: 'Internal server error',
      trace_id: req.trace_id
    });
  }
});

// POST /api/promote
app.post('/api/promote', async (req, res) => {
  try {
    const { artifact_id, target_stage } = req.body;
    
    if (!artifact_id || !target_stage) {
      return res.status(400).json({
        error: 'Missing required fields: artifact_id, target_stage',
        trace_id: req.trace_id
      });
    }

    // Simulate promotion gate evaluation
    const promotion_criteria = {
      canvas: { min_quality: 70, min_coverage: 60 },
      'ai-studio': { min_quality: 80, min_coverage: 75 },
      vercel: { min_quality: 90, min_coverage: 85 },
      production: { min_quality: 95, min_coverage: 90 }
    };

    const criteria = promotion_criteria[target_stage] || { min_quality: 85, min_coverage: 80 };
    const current_quality = Math.random() * 20 + 80; // 80-100
    const current_coverage = Math.random() * 25 + 75; // 75-100

    const promoted = current_quality >= criteria.min_quality && 
                    current_coverage >= criteria.min_coverage;

    state.orchestrators.ops.active_tasks++;
    setTimeout(() => state.orchestrators.ops.active_tasks--, 1000);

    res.json({
      promoted,
      stage: promoted ? target_stage : 'rejected',
      reason: promoted ? 
        `Quality: ${Math.round(current_quality)}%, Coverage: ${Math.round(current_coverage)}%` :
        `Failed criteria - Quality: ${Math.round(current_quality)}% (need ${criteria.min_quality}%), Coverage: ${Math.round(current_coverage)}% (need ${criteria.min_coverage}%)`,
      next_actions: promoted ? 
        [`Deploy to ${target_stage}`, 'Update monitoring', 'Notify stakeholders'] :
        ['Improve quality metrics', 'Increase test coverage', 'Re-evaluate'],
      trace_id: req.trace_id
    });

  } catch (error) {
    console.error('Promotion API error:', error);
    res.status(500).json({
      error: 'Internal server error',
      trace_id: req.trace_id
    });
  }
});

// GET /api/health
app.get('/api/health', (req, res) => {
  const uptime = process.uptime();
  const avg_latency = metrics.requests > 0 ? metrics.total_latency / metrics.requests : 0;
  const error_rate = metrics.requests > 0 ? (metrics.errors / metrics.requests) * 100 : 0;

  const health_status = error_rate < 5 && avg_latency < 1000 ? 'healthy' : 
                       error_rate < 15 && avg_latency < 3000 ? 'degraded' : 'critical';

  res.json({
    status: health_status,
    uptime_seconds: Math.round(uptime),
    golden_signals: {
      traffic_rps: metrics.requests / uptime,
      error_rate_percent: Math.round(error_rate * 100) / 100,
      latency_p95_ms: Math.round(avg_latency * 1.2), // Estimated p95
      saturation_percent: Math.min(100, (state.orchestrators.research.queue_depth + 
                                         state.orchestrators.creative.queue_depth + 
                                         state.orchestrators.dev.queue_depth) * 10)
    },
    orchestrators: state.orchestrators,
    metrics: {
      ...metrics,
      avg_latency_ms: Math.round(avg_latency)
    },
    trace_id: req.trace_id
  });
});

// Task status endpoint
app.get('/api/tasks/:task_id', (req, res) => {
  const task = state.tasks.get(req.params.task_id);
  
  if (!task) {
    return res.status(404).json({
      error: 'Task not found',
      task_id: req.params.task_id,
      trace_id: req.trace_id
    });
  }

  res.json({
    ...task,
    trace_id: req.trace_id
  });
});

// GET /api/status - S^2 Synergy System Status
app.get('/api/status', (req, res) => {
  const active_loops = Array.from(state.communications.closed_loop.values()).filter(loop => loop.status === 'active').length;
  const completed_loops = Array.from(state.communications.closed_loop.values()).filter(loop => loop.status === 'completed').length;
  
  res.json({
    system: 'S^2 Synergy System',
    status: 'operational',
    version: '2.0.0',
    uptime_seconds: process.uptime(),
    orchestrators: state.orchestrators,
    communications: {
      closed_loops: {
        active: active_loops,
        completed: completed_loops,
        total: state.communications.closed_loop.size
      },
      cursor_events: state.communications.cursor_events.size,
      terminal_events: state.communications.terminal_events.size,
      claude_code_events: state.communications.claude_code_events.size,
      relay_communications: state.communications.relay_communications.size
    },
    metrics: {
      ...metrics,
      avg_latency_ms: metrics.requests > 0 ? (metrics.total_latency / metrics.requests).toFixed(2) : 0,
      success_rate: metrics.requests > 0 ? ((metrics.requests - metrics.errors) / metrics.requests * 100).toFixed(1) + '%' : '100%'
    },
    trace_id: req.trace_id,
    timestamp: new Date().toISOString()
  });
});

// GET /api/health - Health check endpoint
app.get('/api/health', (req, res) => {
  res.json({
    status: 'healthy',
    system: 'S^2 Synergy System',
    checks: {
      memory: process.memoryUsage(),
      uptime: process.uptime(),
      orchestrators_online: Object.values(state.orchestrators).filter(o => o.status === 'online').length
    },
    trace_id: req.trace_id,
    timestamp: new Date().toISOString()
  });
});

// GET /api/communications/status - Communication system status
app.get('/api/communications/status', (req, res) => {
  const recent_events = Array.from(state.communications.closed_loop.values())
    .filter(event => Date.now() - Date.parse(event.created_at) < 300000) // Last 5 minutes
    .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
    .slice(0, 10);

  res.json({
    synergy_system: 'S^2',
    communication_channels: {
      closed_loop: {
        active: Array.from(state.communications.closed_loop.values()).filter(loop => loop.status === 'active').length,
        pending_acks: Array.from(state.communications.closed_loop.values()).filter(loop => !loop.ack_received).length,
        total_cycles: metrics.closed_loop_cycles
      },
      cursor: { events: state.communications.cursor_events.size },
      terminal: { events: state.communications.terminal_events.size },
      claude_code: { events: state.communications.claude_code_events.size },
      relay: { communications: state.communications.relay_communications.size }
    },
    recent_activity: recent_events,
    synergy_score: metrics.synergy_score,
    trace_id: req.trace_id,
    timestamp: new Date().toISOString()
  });
});

// Error handling middleware
app.use((err, req, res, next) => {
  console.error('Unhandled error:', err);
  metrics.errors++;
  res.status(500).json({
    error: 'Internal server error',
    trace_id: req.trace_id
  });
});

// 404 handler
app.use((req, res) => {
  res.status(404).json({
    error: 'Endpoint not found',
    path: req.path,
    trace_id: req.trace_id
  });
});

if (require.main === module) {
  app.listen(PORT, () => {
    console.log(JSON.stringify({
      timestamp: new Date().toISOString(),
      message: `🚀 S² Orchestrator started`,
      port: PORT,
      endpoints: [
        '/api/research', '/api/blueprint', '/api/prototype', '/api/evals/run', '/api/promote',
        '/api/communications/closed-loop', '/api/communications/ack', '/api/communications/cursor', '/api/communications/terminal',
        '/api/status', '/api/health', '/api/communications/status'
      ]
    }));
  });
}

module.exports = app;