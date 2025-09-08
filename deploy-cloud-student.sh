#!/bin/bash
set -e

echo "🚀 AiCan Fly - Student Cloud Deployment"
echo "======================================"
echo "Leveraging: GitHub (Education) + Azure (Student) + Google Cloud (Ultra)"

# Configuration
PROJECT_NAME="aican-fly"
GITHUB_REPO="https://github.com/YOUR_USERNAME/AiCan_2.0.git"  # Update this
AZURE_RESOURCE_GROUP="aican-fly-rg"
AZURE_LOCATION="eastus"
GCP_PROJECT_ID="aican-fly-ultra"  # Update this
GCP_REGION="us-central1"

echo ""
echo "📋 Deployment Plan:"
echo "  🐙 GitHub: Repository + Codespaces (development)"
echo "  ☁️  Azure: Container Instances (PM2 agents) - Student free tier"
echo "  🔷 Google: Cloud Run (webhooks + CRM) - Ultra account"
echo "  ⚡ Vercel: Fly frontend (Next.js) - Free tier"

# Function to check tool availability
check_tool() {
    if ! command -v $1 &> /dev/null; then
        echo "❌ $1 not found. Please install: $2"
        return 1
    else
        echo "✅ $1 ready"
        return 0
    fi
}

echo ""
echo "🔧 Checking Prerequisites..."
check_tool "git" "git"
check_tool "gh" "GitHub CLI (gh)"
check_tool "az" "Azure CLI"
check_tool "gcloud" "Google Cloud CLI"
check_tool "vercel" "Vercel CLI (npm install -g vercel)"

echo ""
echo "🐙 Phase 1: GitHub Setup"
echo "------------------------"

# Push to GitHub (if remote not set)
if ! git remote get-url origin &>/dev/null; then
    echo "🔗 Setting up GitHub remote..."
    read -p "Enter your GitHub username: " github_username
    git remote add origin "https://github.com/$github_username/AiCan_2.0.git"
    echo "📝 Please create the repository on GitHub first if it doesn't exist"
    read -p "Press Enter when repository is created..."
fi

echo "📤 Pushing to GitHub..."
git push -u origin main || git push origin main

echo "✅ GitHub repository updated"
echo "🌐 Codespaces: Open https://github.com/$(git remote get-url origin | sed 's/.*github.com[:/]\(.*\)\.git.*/\1/')/codespaces"

echo ""
echo "☁️  Phase 2: Azure Container Instances"
echo "-------------------------------------"

read -p "Deploy to Azure Container Instances? (y/n): " deploy_azure
if [[ $deploy_azure == "y" ]]; then
    echo "🔐 Logging into Azure (use your student account)..."
    az login --use-device-code

    echo "📦 Creating resource group..."
    az group create --name $AZURE_RESOURCE_GROUP --location $AZURE_LOCATION

    echo "🏗️  Creating storage account for persistent volume..."
    STORAGE_ACCOUNT="aicanfly$(date +%s | tail -c 6)"
    az storage account create \
        --resource-group $AZURE_RESOURCE_GROUP \
        --name $STORAGE_ACCOUNT \
        --location $AZURE_LOCATION \
        --sku Standard_LRS

    echo "📂 Creating file share..."
    STORAGE_KEY=$(az storage account keys list --resource-group $AZURE_RESOURCE_GROUP --account-name $STORAGE_ACCOUNT --query '[0].value' --output tsv)
    az storage share create --name aican-fly-share --account-name $STORAGE_ACCOUNT --account-key $STORAGE_KEY

    echo "🚀 Deploying container instance..."
    # Replace storage account in YAML
    sed "s/aicanflystorage/$STORAGE_ACCOUNT/g" azure-container-deploy.yml > azure-container-deploy-temp.yml
    sed "s/\${AZURE_STORAGE_KEY}/$STORAGE_KEY/g" azure-container-deploy-temp.yml > azure-container-deploy-final.yml

    az container create --resource-group $AZURE_RESOURCE_GROUP --file azure-container-deploy-final.yml

    echo "✅ Azure deployment complete!"
    echo "🌐 Container URL: http://aican-fly-agents.eastus.azurecontainer.io"

    rm azure-container-deploy-temp.yml azure-container-deploy-final.yml
else
    echo "⏭️  Skipping Azure deployment"
fi

echo ""
echo "🔷 Phase 3: Google Cloud Run"
echo "----------------------------"

read -p "Deploy to Google Cloud Run? (y/n): " deploy_gcp
if [[ $deploy_gcp == "y" ]]; then
    echo "🔐 Logging into Google Cloud (use your ultra account)..."
    gcloud auth login

    read -p "Enter your Google Cloud Project ID: " gcp_project
    gcloud config set project $gcp_project

    echo "🏗️  Enabling required APIs..."
    gcloud services enable cloudbuild.googleapis.com
    gcloud services enable run.googleapis.com
    gcloud services enable containerregistry.googleapis.com

    echo "🚀 Building and deploying with Cloud Build..."
    gcloud builds submit --config cloudbuild.yaml .

    echo "✅ Google Cloud deployment complete!"
    echo "🌐 Webhook service: https://aican-webhooks-[hash]-uc.a.run.app"
    echo "🌐 CRM service: https://aican-crm-[hash]-uc.a.run.app"
else
    echo "⏭️  Skipping Google Cloud deployment"
fi

echo ""
echo "⚡ Phase 4: Vercel Deployment"
echo "----------------------------"

read -p "Deploy Fly app to Vercel? (y/n): " deploy_vercel
if [[ $deploy_vercel == "y" ]]; then
    echo "🔐 Setting up Vercel..."
    cd apps/aican-fly

    echo "🔑 Setting up environment variables..."
    read -p "Enter your Gemini API key: " gemini_key
    vercel env add GEMINI_API_KEY production <<< "$gemini_key"
    vercel env add GEMINI_API_KEY preview <<< "$gemini_key"
    vercel env add GEMINI_API_KEY development <<< "$gemini_key"

    echo "🚀 Deploying to Vercel..."
    vercel --prod --yes

    cd ../..
    echo "✅ Vercel deployment complete!"
else
    echo "⏭️  Skipping Vercel deployment"
fi

echo ""
echo "🎉 Deployment Summary"
echo "===================="
echo "✅ GitHub: Repository with Codespaces ready"
echo "✅ Azure: Container instances (if deployed)"
echo "✅ Google: Cloud Run services (if deployed)"
echo "✅ Vercel: Fly frontend (if deployed)"

echo ""
echo "🔗 Quick Access URLs:"
echo "📝 Codespaces: https://github.com/$(git remote get-url origin | sed 's/.*github.com[:/]\(.*\)\.git.*/\1/')/codespaces"
echo "📊 Azure Portal: https://portal.azure.com"
echo "🔷 Google Console: https://console.cloud.google.com"
echo "⚡ Vercel Dashboard: https://vercel.com/dashboard"

echo ""
echo "🛠️  Next Steps:"
echo "1. Open Codespaces for development"
echo "2. Configure domain names for production services"
echo "3. Set up monitoring and alerts"
echo "4. Configure CI/CD automation"

echo ""
echo "💰 Cost Optimization:"
echo "• Azure: Free tier covers small containers"
echo "• Google: \$300 credit + always-free tier"
echo "• Vercel: Free tier for personal projects"
echo "• GitHub: Education pack includes Codespaces hours"

./scripts/log-to-notion.sh "AiCan Fly cloud deployment completed across all student accounts" 2>/dev/null || echo "📝 Notion logging not configured"
