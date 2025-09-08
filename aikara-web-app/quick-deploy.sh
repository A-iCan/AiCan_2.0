#!/bin/bash

echo "🚀 Quick Deploy - AiKara Web App"

cd "$(dirname "$0")"

# Install dependencies if needed
if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
fi

# Build for production
echo "🔨 Building for production..."
npm run build

# Deploy using npx vercel (no global install needed)
echo "☁️  Deploying to Vercel..."
npx vercel --prod --yes
