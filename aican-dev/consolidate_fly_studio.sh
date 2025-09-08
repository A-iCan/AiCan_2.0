#!/usr/bin/env bash
set -euo pipefail

echo "🚀 Consolidating AiCan Fly for Google AI Studio Ultra"
echo "=================================================="

# Step 1: Create microservices scaffold
echo "📦 Creating microservice architecture..."
mkdir -p services/{ui,ai-gateway,search,booking}

# UI Service (Next.js)
cat > services/ui/package.json << 'EOF'
{
  "name": "aican-fly-ui",
  "version": "1.0.0",
  "scripts": {
    "dev": "next dev -p 3002",
    "build": "next build",
    "start": "next start -p 3002"
  },
  "dependencies": {
    "next": "^14.0.0",
    "react": "^18.0.0",
    "react-dom": "^18.0.0",
    "@tailwindcss/forms": "^0.5.0",
    "tailwindcss": "^3.4.0"
  }
}
EOF

# AI Gateway Service
cat > services/ai-gateway/index.js << 'EOF'
const express = require('express');
const app = express();
const port = 3003;

app.use(express.json());

app.get('/health', (req, res) => {
  res.json({
    service: 'ai-gateway',
    status: 'healthy',
    timestamp: new Date().toISOString()
  });
});

app.post('/recommendations', async (req, res) => {
  const { searchParams, userPreferences } = req.body;

  // AI recommendation logic here
  res.json({
    recommendations: [
      { type: 'price_alert', message: 'Prices typically drop 15% on this route' },
      { type: 'alternative_route', message: 'Consider flying via LAX for better prices' },
      { type: 'timing', message: 'Departing 2 hours earlier saves $150' }
    ],
    confidence: 0.85
  });
});

app.listen(port, () => {
  console.log(`🧠 AI Gateway running on port ${port}`);
});
EOF

# Search Service
cat > services/search/index.js << 'EOF'
const express = require('express');
const app = express();
const port = 3004;

app.use(express.json());

app.get('/health', (req, res) => {
  res.json({
    service: 'search',
    status: 'healthy',
    timestamp: new Date().toISOString()
  });
});

app.post('/flights/search', async (req, res) => {
  const { mode, from, to, departureDate, arrivalDate } = req.body;

  // Mock flight search results
  const flights = [
    {
      id: 'FL001',
      airline: 'American Airlines',
      flight: 'AA 1234',
      departure: { airport: from, time: '08:00', date: departureDate },
      arrival: { airport: to, time: '11:30', date: departureDate },
      price: 350,
      duration: '3h 30m'
    },
    {
      id: 'FL002',
      airline: 'Delta',
      flight: 'DL 5678',
      departure: { airport: from, time: '14:15', date: departureDate },
      arrival: { airport: to, time: '17:45', date: departureDate },
      price: 425,
      duration: '3h 30m'
    }
  ];

  res.json({
    searchMode: mode,
    results: flights,
    totalResults: flights.length,
    searchTime: '0.15s'
  });
});

app.listen(port, () => {
  console.log(`🔍 Search Service running on port ${port}`);
});
EOF

# Booking Service
cat > services/booking/index.js << 'EOF'
const express = require('express');
const app = express();
const port = 3005;

app.use(express.json());

app.get('/health', (req, res) => {
  res.json({
    service: 'booking',
    status: 'healthy',
    timestamp: new Date().toISOString()
  });
});

app.post('/bookings', async (req, res) => {
  const { flightId, passengerInfo, paymentInfo } = req.body;

  // Mock booking creation
  const bookingId = `BK${Date.now()}`;

  res.json({
    bookingId,
    status: 'confirmed',
    flightId,
    confirmationCode: `AC${Math.random().toString(36).substr(2, 6).toUpperCase()}`,
    createdAt: new Date().toISOString()
  });
});

app.listen(port, () => {
  console.log(`✈️  Booking Service running on port ${port}`);
});
EOF

# PM2 ecosystem configuration
cat > ecosystem.config.js << 'EOF'
module.exports = {
  apps: [
    {
      name: 'aican-fly-ai-gateway',
      script: 'services/ai-gateway/index.js',
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '1G',
      env: {
        NODE_ENV: 'development',
        PORT: 3003
      }
    },
    {
      name: 'aican-fly-search',
      script: 'services/search/index.js',
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '1G',
      env: {
        NODE_ENV: 'development',
        PORT: 3004
      }
    },
    {
      name: 'aican-fly-booking',
      script: 'services/booking/index.js',
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '1G',
      env: {
        NODE_ENV: 'development',
        PORT: 3005
      }
    }
  ]
};
EOF

echo "✅ Microservices scaffold created"

# Step 2: Install dependencies
echo "📦 Installing dependencies..."
cd services/ai-gateway && npm init -y && npm install express
cd ../search && npm init -y && npm install express
cd ../booking && npm init -y && npm install express
cd ../..

# Step 3: Start microservices
echo "🚀 Starting microservices with PM2..."
pm2 start ecosystem.config.js
pm2 save

echo "✅ Microservices running:"
echo "   🧠 AI Gateway:    http://localhost:3003"
echo "   🔍 Search Service: http://localhost:3004"
echo "   ✈️  Booking Service: http://localhost:3005"

# Step 4: Test services
echo "🧪 Testing service health..."
sleep 2
curl -s http://localhost:3003/health | jq .
curl -s http://localhost:3004/health | jq .
curl -s http://localhost:3005/health | jq .

echo ""
echo "🎯 Google AI Studio Deliverable Ready:"
echo "   📄 fly-studio.md - Comprehensive project documentation"
echo "   🏗️  Microservices - Running and healthy"
echo "   📊 SRE Dashboard - http://localhost:3001"
echo "   💻 Enterprise Monitor - http://localhost:8889"
echo ""
echo "📋 Next Steps:"
echo "   1. Upload fly-studio.md to Google AI Studio"
echo "   2. Use Gemini Canvas for UI prototyping"
echo "   3. Generate React components with TypeScript"
echo "   4. Integrate with microservice APIs"
echo ""
echo "✨ AiCan Fly is ready for rapid AI-powered development!"
