#!/usr/bin/env node
/**
 * S³ Synergy Hub - Central orchestrator for Terminal + Notion coordination
 * Streets · Story · Stewardship microservice
 */

const express = require('express');
const { createClient } = require('redis');
const app = express();

const PORT = process.env.PORT || 8080;
const REDIS_URL = process.env.S2_REDIS_URL || 'redis://127.0.0.1:6379';
const NOTION_WEBHOOK_URL = process.env.NOTION_WEBHOOK_URL || '';

app.use(express.json());

// Active sessions tracking (in-memory for now, could use Redis)
const activeSessions = new Map();
const taskRegistry = new Map();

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
