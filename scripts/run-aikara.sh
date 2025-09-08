#!/bin/bash

# Simple script to run AiKara locally

echo "🎤 Starting AiKara Karaoke App..."
echo "================================"

cd aikara-web-app

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
fi

echo "🚀 Starting server..."
echo ""
echo "✅ Server will be available at: http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Run on default port 3000
PORT=3000 npm run dev
