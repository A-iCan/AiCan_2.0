#!/bin/bash

# MergeProof GCP Production Deployment Script
# Usage: ./deploy-to-gcp.sh <PROJECT_ID> <REGION>

set -e

PROJECT_ID="${1:-mergeproof-prod}"
REGION="${2:-us-central1}"
SERVICE_NAME="mergeproof-prod"

echo "=================================================="
echo "MergeProof Production Deployment to GCP"
echo "=================================================="
echo "Project ID: $PROJECT_ID"
echo "Region: $REGION"
echo ""

# Step 1: Set GCP Project
echo "Step 1: Setting GCP project..."
gcloud config set project $PROJECT_ID

# Step 2: Enable APIs
echo "Step 2: Enabling required APIs..."
gcloud services enable \
  cloudsql.googleapis.com \
  cloudrun.googleapis.com \
  secretmanager.googleapis.com \
  logging.googleapis.com \
  monitoring.googleapis.com \
  cloudresourcemanager.googleapis.com

# Step 3: Create Cloud SQL Instance
echo "Step 3: Creating Cloud SQL PostgreSQL instance..."
gcloud sql instances create $SERVICE_NAME \
  --database-version=POSTGRES_14 \
  --tier=db-f1-micro \
  --region=$REGION \
  --availability-type=REGIONAL \
  --backup-start-time=03:00 \
  --retained-backups-count=30 \
  --transaction-log-retention-days=7 \
  --enable-bin-log || true

# Step 4: Create Database
echo "Step 4: Creating database..."
gcloud sql databases create mergeproof \
  --instance=$SERVICE_NAME \
  --charset=UTF8 || true

# Step 5: Create Application User
echo "Step 5: Creating application user..."
PASSWORD=$(openssl rand -base64 32)
gcloud sql users create mergeproof-app \
  --instance=$SERVICE_NAME \
  --password=$PASSWORD || true

echo "Database password: $PASSWORD"

# Step 6: Get Connection Details
echo "Step 6: Getting connection details..."
PUBLIC_IP=$(gcloud sql instances describe $SERVICE_NAME \
  --format="value(ipAddresses[0].ipAddress)")
echo "Database IP: $PUBLIC_IP"

# Step 7: Build Docker Image
echo "Step 7: Building Docker image..."
gcloud auth configure-docker gcr.io
docker build -t gcr.io/$PROJECT_ID/$SERVICE_NAME:v1.0 .

# Step 8: Push to Container Registry
echo "Step 8: Pushing image to Container Registry..."
docker push gcr.io/$PROJECT_ID/$SERVICE_NAME:v1.0

# Step 9: Deploy to Cloud Run
echo "Step 9: Deploying to Cloud Run..."
DATABASE_URL="postgresql://mergeproof-app:$PASSWORD@$PUBLIC_IP:5432/mergeproof"

gcloud run deploy $SERVICE_NAME \
  --image=gcr.io/$PROJECT_ID/$SERVICE_NAME:v1.0 \
  --platform=managed \
  --region=$REGION \
  --allow-unauthenticated \
  --memory=512Mi \
  --cpu=2 \
  --timeout=60 \
  --max-instances=10 \
  --min-instances=1 \
  --set-env-vars DATABASE_URL="$DATABASE_URL"

# Step 10: Get Service URL
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME \
  --region=$REGION \
  --format='value(status.url)')

echo ""
echo "=================================================="
echo "Deployment Complete!"
echo "=================================================="
echo "Service URL: $SERVICE_URL"
echo "Health Check: curl $SERVICE_URL/v1/mergeproof/health"
echo ""
echo "Save these credentials securely:"
echo "Database Host: $PUBLIC_IP"
echo "Database User: mergeproof-app"
echo "Database Password: $PASSWORD"
echo "Database Name: mergeproof"

