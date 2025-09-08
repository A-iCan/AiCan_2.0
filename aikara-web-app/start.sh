#!/bin/bash

echo "🎵 Starting AiKara Web App..."

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
  echo "📦 Installing dependencies..."
  npm install
fi

# Create next-env.d.ts if it doesn't exist
if [ ! -f "next-env.d.ts" ]; then
  echo "/// <reference types=\"next\" />" > next-env.d.ts
  echo "/// <reference types=\"next/image-types/global\" />" >> next-env.d.ts
fi

# Start the development server
echo "🚀 Starting development server on http://localhost:3003"
npm run dev
