#!/bin/bash

echo "🚀 Deploying AiKara Web App..."

# Deploy to Vercel without configuration prompts
npx vercel --prod --yes --name aikara-web-app

echo "✅ Deployment initiated!"
echo "Check your Vercel dashboard for the deployment URL"
