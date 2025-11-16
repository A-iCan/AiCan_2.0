#!/bin/bash
# Quick setup for Google Cloud Build automation

set -e

echo "🚀 Setting up Google Cloud Build Automation"
echo "==========================================="
echo

# Set project
PROJECT_ID="gen-lang-client-0749691400"
echo "📦 Using GCP Project: $PROJECT_ID"
gcloud config set project $PROJECT_ID

# Enable required APIs
echo
echo "🔧 Enabling required APIs..."
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable containerregistry.googleapis.com

echo
echo "✅ APIs enabled!"
echo
echo "📋 NEXT STEPS (Manual - 2 minutes):"
echo
echo "1. Open Cloud Build Triggers:"
echo "   https://console.cloud.google.com/cloud-build/triggers?project=$PROJECT_ID"
echo
echo "2. Click 'CREATE TRIGGER'"
echo
echo "3. Configure:"
echo "   - Name: aican-main-ci"
echo "   - Event: Push to a branch"
echo "   - Source: GitHub (connect A-iCan/AiCan_2.0)"
echo "   - Branch: ^main$"
echo "   - Build config: Cloud Build configuration file"
echo "   - Location: /cloudbuild.yaml"
echo
echo "4. Click CREATE"
echo
echo "5. Test with: git push origin main"
echo
echo "🎉 Automation will be fully restored!"
