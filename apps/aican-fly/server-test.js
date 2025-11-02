#!/usr/bin/env node

const http = require('http');
const url = require('url');

const PORT = process.env.FLY_PORT || process.env.PORT || 3007;

// Mock Duffel API data for testing
const mockInspirationDeals = [
  {
    id: 'fallback_001',
    destination: 'Paris, France',
    destination_code: 'CDG',
    price: { amount: '349.00', currency: 'USD' },
    departure_date: '2025-10-15',
    return_date: '2025-10-22',
    airline: 'Air France',
    airline_code: 'AF',
    duration: 'PT8H30M',
    highlights: ['Eiffel Tower', 'Louvre Museum', 'Notre Dame'],
    aircraft: 'Airbus A350',
    stops: 0,
    duffel_offer_id: 'test_offer_001'
  },
  {
    id: 'fallback_002',
    destination: 'Tokyo, Japan',
    destination_code: 'NRT',
    price: { amount: '789.00', currency: 'USD' },
    departure_date: '2025-11-08',
    return_date: '2025-11-18',
    airline: 'Japan Airlines',
    airline_code: 'JL',
    duration: 'PT12H45M',
    highlights: ['Mount Fuji', 'Temple Tours', 'Cherry Blossoms'],
    aircraft: 'Boeing 787',
    stops: 1,
    duffel_offer_id: 'test_offer_002'
  }
];

const mockCheapestDeals = [
  {
    id: 'cheap_001',
    origin: 'LAX',
    destination: 'JFK',
    price: { amount: '299.99', currency: 'USD' },
    departure_date: '2025-02-15',
    airline: 'American Airlines',
    airline_code: 'AA',
    duration: 'PT5H30M',
    stops: 0,
    duffel_offer_id: 'test_offer_cheap_001'
  },
  {
    id: 'cheap_002',
    origin: 'LAX',
    destination: 'JFK',
    price: { amount: '345.50', currency: 'USD' },
    departure_date: '2025-02-15',
    airline: 'Delta Airlines',
    airline_code: 'DL',
    duration: 'PT6H15M',
    stops: 1,
    duffel_offer_id: 'test_offer_cheap_002'
  }
];

// Simple JWT token generation for testing
function generateTestJWT() {
  const payload = {
    session_id: `session_${Date.now()}`,
    expires_at: new Date(Date.now() + 3600000).toISOString(), // 1 hour
    user_id: 'test_user_456'
  };
  
  // Simple base64 encoding for testing (not secure)
  const token = Buffer.from(JSON.stringify(payload)).toString('base64');
  return { token, payload };
}

const server = http.createServer((req, res) => {
  const reqUrl = new URL(req.url, `http://localhost:${PORT}`);
  const pathname = reqUrl.pathname;
  
  // CORS headers
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');
  
  if (req.method === 'OPTIONS') {
    res.writeHead(204);
    res.end();
    return;
  }

  console.log(`${new Date().toISOString()} ${req.method} ${pathname}`);

  if (pathname === '/api/health') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      status: 'healthy',
      timestamp: new Date().toISOString(),
      port: PORT,
      features: {
        jwt_auth: true,
        duffel_api: true,
        golden_signals: true
      },
      version: '1.0.0'
    }));
    return;
  }

  if (pathname === '/api/deals/inspiration') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      status: 'success',
      data: mockInspirationDeals,
      meta: {
        total: mockInspirationDeals.length,
        filters_applied: {
          origin: reqUrl.searchParams.get('origin') || 'LAX',
          budget_max: reqUrl.searchParams.get('budget_max') || null
        },
        timestamp: new Date().toISOString(),
        request_id: `insp_${Date.now()}`,
        data_source: 'fallback',
        environment: 'test'
      }
    }));
    return;
  }

  if (pathname === '/api/deals/cheapest') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      status: 'success',
      data: mockCheapestDeals,
      meta: {
        total: mockCheapestDeals.length,
        filters_applied: {
          origin: reqUrl.searchParams.get('origin') || 'LAX',
          destination: reqUrl.searchParams.get('destination') || 'JFK',
          departure_date: reqUrl.searchParams.get('departure_date') || '2025-02-15'
        },
        timestamp: new Date().toISOString(),
        data_source: 'fallback'
      }
    }));
    return;
  }

  if (pathname === '/api/purchase/initiate' && req.method === 'POST') {
    let body = '';
    req.on('data', chunk => {
      body += chunk.toString();
    });
    
    req.on('end', () => {
      try {
        const purchaseData = JSON.parse(body);
        const jwtData = generateTestJWT();
        
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({
          status: 'success',
          data: {
            session_id: jwtData.payload.session_id,
            expires_at: jwtData.payload.expires_at,
            purchase_token: jwtData.token,
            amount: purchaseData.amount,
            currency: purchaseData.currency || 'USD',
            flight_id: purchaseData.flightId
          }
        }));
      } catch (error) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({
          status: 'error',
          error: { message: 'Invalid request body' }
        }));
      }
    });
    return;
  }

  if (pathname === '/api/purchase/confirm' && req.method === 'POST') {
    let body = '';
    req.on('data', chunk => {
      body += chunk.toString();
    });
    
    req.on('end', () => {
      try {
        const confirmData = JSON.parse(body);
        const authHeader = req.headers.authorization;
        
        if (!authHeader || !authHeader.startsWith('Bearer ')) {
          res.writeHead(401, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({
            status: 'error',
            error: { message: 'Missing or invalid authorization header' }
          }));
          return;
        }

        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({
          status: 'success',
          data: {
            booking_id: `booking_${Date.now()}`,
            confirmation_code: `AICAN${Math.random().toString(36).substr(2, 6).toUpperCase()}`,
            payment: {
              status: 'completed',
              transaction_id: `txn_${Date.now()}`
            },
            passengers: confirmData.passengers || [],
            duffel_booking: {
              id: `duffel_${Date.now()}`,
              reference: `DF${Math.random().toString(36).substr(2, 8).toUpperCase()}`
            }
          }
        }));
      } catch (error) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({
          status: 'error',
          error: { message: 'Invalid request body' }
        }));
      }
    });
    return;
  }

  if (pathname === '/api/monitoring/golden-signals') {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({
      status: 'success',
      golden_signals: {
        overallHealth: 'healthy',
        traffic: { totalRequests: 42 },
        latency: { p95: 150 },
        errors: { errorRate: 0.5 }
      },
      timestamp: new Date().toISOString()
    }));
    return;
  }

  // 404 for unknown routes
  res.writeHead(404, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify({
    status: 'error',
    error: { message: 'Not Found', path: pathname }
  }));
});

server.listen(PORT, () => {
  console.log(`🚀 AiCan Fly Test Server running on http://localhost:${PORT}`);
  console.log(`📡 S³ GPS: ${process.env.S3_PROJECT || 'undefined'}|${process.env.S3_GROUP || 'undefined'}|${process.env.S3_INSTANCE || 'undefined'}`);
  console.log(`🔗 Test health: curl http://localhost:${PORT}/api/health`);
});

// Graceful shutdown
process.on('SIGTERM', () => {
  console.log('Received SIGTERM, shutting down gracefully');
  server.close(() => {
    console.log('Server closed');
    process.exit(0);
  });
});

process.on('SIGINT', () => {
  console.log('Received SIGINT, shutting down gracefully');
  server.close(() => {
    console.log('Server closed');
    process.exit(0);
  });
});