#!/usr/bin/env node

import http from 'http';
import url from 'url';
import { GoogleGenerativeAI } from '@google/generative-ai';

// Initialize Gemini with proper model name
const genAI = process.env.GEMINI_API_KEY ? new GoogleGenerativeAI(process.env.GEMINI_API_KEY) : null;
const modelId = process.env.GEMINI_API_MODEL || 'gemini-1.5-flash';

const PORT = process.env.PORT || process.env.FLY_PORT || 3006;

// Simple health endpoint
const healthHandler = (req, res) => {
  res.writeHead(200, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify({
    ok: true,
    ts: Date.now(),
    service: "aican-fly",
    version: "1.0.0",
    port: PORT
  }));
};

// Golden Signals metrics helper
import { createClient } from 'redis';
const emitMetric = async (event) => {
  try {
    const c = createClient({ url: process.env.S3_REDIS_URL || 'redis://127.0.0.1:6379' });
    await c.connect();
    await c.xAdd('s2:telemetry', '*', {
      route: event.route,
      status: String(event.status),
      ms: String(event.ms),
      ts: String(event.ts || Date.now())
    });
    await c.quit();
  } catch (e) {
    console.error('Metrics emission failed:', e.message);
  }
};

// Gemini-powered arrivals endpoint
const arrivalsHandler = async (req, res) => {
  const t0 = Date.now();
  let status = 200;
  
  const reqUrl = new URL(req.url, `http://localhost:${PORT}`);
  const query = reqUrl.searchParams.get('q') || 'flight arrivals today';
  const format = reqUrl.searchParams.get('format') || 'json';

  if (!genAI) {
    status = 503;
    res.writeHead(status, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'Gemini API not configured', hint: 'Set GEMINI_API_KEY environment variable' }));
    await emitMetric({ route: '/api/arrivals', status, ms: Date.now() - t0 });
    return;
  }

  try {
    const prompt = `Generate flight arrival information for the query: "${query}". 
Respond with realistic mock data in JSON format with this structure:
{
  "arrivals": [
    {
      "flight": "AA123",
      "airline": "American Airlines",
      "from": "JFK",
      "to": "LAX", 
      "scheduled": "2025-09-05T14:30:00Z",
      "estimated": "2025-09-05T14:35:00Z",
      "status": "On Time",
      "gate": "B12",
      "terminal": "3"
    }
  ],
  "generated_at": "${new Date().toISOString()}",
  "query": "${query}"
}
Generate 3-8 realistic flights.`;

    const model = genAI.getGenerativeModel({ model: modelId });
    const result = await model.generateContent(prompt);
    const response = await result.response;
    let text = response.text();
    
    // Extract JSON from response
    const jsonMatch = text.match(/\{[\s\S]*\}/);
    if (jsonMatch) {
      const arrivalsData = JSON.parse(jsonMatch[0]);
      status = 200;
      res.writeHead(status, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify(arrivalsData));
    } else {
      throw new Error('No valid JSON found in Gemini response');
    }
  } catch (error) {
    console.error('Gemini API error:', error);
    status = 500;
    res.writeHead(status, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ 
      error: 'Failed to generate arrivals data', 
      details: error.message,
      fallback: {
        arrivals: [
          {
            flight: "MOCK001",
            airline: "Mock Airways",
            from: "API",
            to: "ERR",
            scheduled: new Date().toISOString(),
            estimated: new Date().toISOString(),
            status: "Service Unavailable",
            gate: "--",
            terminal: "--"
          }
        ],
        generated_at: new Date().toISOString(),
        query: query
      }
    }));
  } finally {
    // Emit Golden Signals metrics
    await emitMetric({ route: '/api/arrivals', status, ms: Date.now() - t0 });
  }
};

// Mock Amadeus deals endpoints
const dealsInspirationHandler = (req, res) => {
  const reqUrl = new URL(req.url, `http://localhost:${PORT}`);
  const origin = reqUrl.searchParams.get('origin') || '';
  const maxPrice = reqUrl.searchParams.get('maxPrice') || '';

  if (!origin) {
    res.writeHead(400, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'origin required' }));
    return;
  }

  // Mock response for development
  res.writeHead(200, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify({
    data: [
      {
        type: "flight-destination",
        origin: origin,
        destination: "LAX",
        departureDate: "2025-09-15",
        price: { total: "299.99", currency: "USD" }
      },
      {
        type: "flight-destination",
        origin: origin,
        destination: "NRT",
        departureDate: "2025-09-20",
        price: { total: "899.99", currency: "USD" }
      }
    ]
  }));
};

const dealsCheapestHandler = (req, res) => {
  const reqUrl = new URL(req.url, `http://localhost:${PORT}`);
  const origin = reqUrl.searchParams.get('origin') || '';
  const destination = reqUrl.searchParams.get('destination') || '';

  if (!origin || !destination) {
    res.writeHead(400, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'origin & destination required' }));
    return;
  }

  // Mock response for development
  res.writeHead(200, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify({
    data: [
      {
        type: "flight-date",
        origin: origin,
        destination: destination,
        departureDate: "2025-09-15",
        price: { total: "299.99", currency: "USD" }
      },
      {
        type: "flight-date",
        origin: origin,
        destination: destination,
        departureDate: "2025-09-18",
        price: { total: "319.99", currency: "USD" }
      }
    ]
  }));
};

// Synthetic enqueue handler for testing Cloud Run workflow
const enqueueHandler = async (req, res) => {
  const t0 = Date.now();
  let status = 200;
  
  const reqUrl = new URL(req.url, `http://localhost:${PORT}`);
  const taskType = reqUrl.searchParams.get('task') || 'smoke';
  const data = reqUrl.searchParams.get('data') || '{}';
  
  try {
    const c = createClient({ url: process.env.S3_REDIS_URL || 'redis://127.0.0.1:6379' });
    await c.connect();
    
    // Enqueue task to Redis Streams (matches S² queue format)
    const taskId = await c.xAdd('s2:grind', '*', {
      task: taskType,
      data: data,
      enqueued_at: Date.now().toString(),
      source: 'api_enqueue',
      priority: 'normal'
    });
    
    await c.quit();
    
    status = 200;
    res.writeHead(status, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      ok: true,
      task_id: taskId,
      task: taskType,
      data: JSON.parse(data),
      enqueued_at: new Date().toISOString(),
      message: `Task ${taskType} enqueued for Cloud Run processing`
    }));
    
    console.log(`📥 Enqueued task: ${taskType} (${taskId})`);
    
  } catch (error) {
    console.error('❌ Enqueue error:', error);
    status = 500;
    res.writeHead(status, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ 
      error: 'Failed to enqueue task', 
      details: error.message,
      task: taskType
    }));
  } finally {
    // Emit metrics for enqueue operation
    await emitMetric({ route: '/api/enqueue', status, ms: Date.now() - t0 });
  }
};

// Simple router
const server = http.createServer((req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') {
    res.writeHead(200);
    res.end();
    return;
  }

  console.log(`${new Date().toISOString()} ${req.method} ${req.url}`);

  if (req.url === '/api/health') {
    return healthHandler(req, res);
  }
  
  if (req.url.startsWith('/api/deals/inspiration')) {
    return dealsInspirationHandler(req, res);
  }
  
  if (req.url.startsWith('/api/deals/cheapest')) {
    return dealsCheapestHandler(req, res);
  }
  
  if (req.url.startsWith('/api/arrivals')) {
    return arrivalsHandler(req, res);
  }
  
  if (req.url.startsWith('/api/enqueue')) {
    return enqueueHandler(req, res);
  }

  // Handle invalid API routes with 404
  if (req.url.startsWith('/api/')) {
    res.writeHead(404, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'Not found' }));
    return;
  }

  // Default response for non-API routes
  res.writeHead(200, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify({
    message: "AiCan Fly Development Server",
    endpoints: [
      "GET /api/health",
      "GET /api/arrivals?q=flights from JFK today",
      "GET /api/deals/inspiration?origin=SGN&maxPrice=600",
      "GET /api/deals/cheapest?origin=SGN&destination=PDX",
      "GET /api/enqueue?task=smoke&data={\"test\":true}"
    ],
    port: PORT,
    gps: `${process.env.S3_PROJECT}|${process.env.S3_GROUP}|${process.env.S3_ROLE}`
  }));
});

// Production-friendly timeouts (Node docs & guidance)
server.keepAliveTimeout = 10000;
server.headersTimeout   = 12000; // must be > keepAliveTimeout
server.requestTimeout   = 15000;
server.setTimeout(15000);

server.listen(PORT, () => {
  console.log(`🚀 AiCan Fly server running on http://localhost:${PORT}`);
  console.log(`📡 S³ GPS: ${process.env.S3_PROJECT}|${process.env.S3_GROUP}|${process.env.S3_ROLE}`);
  console.log(`🔗 Test health: curl http://localhost:${PORT}/api/health`);
});

// Graceful shutdown
process.on('SIGINT', () => {
  console.log('\n🛑 Server shutting down...');
  server.close(() => {
    process.exit(0);
  });
});