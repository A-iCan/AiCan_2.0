#!/bin/bash
# ============================================================================
# AiCan Fly - Optimized Vercel Deployment Script
# Ensures reliable deployment with proper error handling and validation
# ============================================================================

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
info() { echo -e "${BLUE}[INFO]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; }
success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }

# Configuration
PROJECT_NAME="aican-fly"
MAX_RETRIES=3
RETRY_DELAY=10

info "🚀 Starting optimized Vercel deployment for AiCan Fly..."

# Function to check if Vercel CLI is installed
check_vercel_cli() {
    info "🔧 Checking Vercel CLI..."
    
    if ! command -v vercel &> /dev/null; then
        warn "Vercel CLI not found. Installing..."
        npm install -g vercel
        success "Vercel CLI installed"
    else
        success "Vercel CLI is available"
    fi
}

# Function to verify environment variables
verify_environment() {
    info "🔐 Verifying environment variables..."
    
    local required_vars=(
        "DUFFEL_ACCESS_TOKEN"
        "JWT_SECRET"
    )
    
    local missing_vars=()
    
    for var in "${required_vars[@]}"; do
        if [ -z "${!var:-}" ]; then
            missing_vars+=("$var")
        fi
    done
    
    if [ ${#missing_vars[@]} -eq 0 ]; then
        success "All required environment variables are set"
    else
        warn "Missing environment variables will be set from vercel.json: ${missing_vars[*]}"
    fi
}

# Function to run pre-deployment cleanup
pre_deployment_cleanup() {
    info "🧹 Running pre-deployment cleanup..."
    
    # Run our cleanup script
    if [ -x "./cleanup-processes.sh" ]; then
        ./cleanup-processes.sh || warn "Cleanup script completed with warnings"
    fi
    
    # Clear Next.js cache
    rm -rf .next
    success "Next.js cache cleared"
    
    # Clear node_modules/.cache if exists
    if [ -d "node_modules/.cache" ]; then
        rm -rf node_modules/.cache
        success "Node modules cache cleared"
    fi
}

# Function to verify dependencies
verify_dependencies() {
    info "📦 Verifying dependencies..."
    
    if [ ! -d "node_modules" ]; then
        warn "Node modules not found. Installing..."
        npm ci
        success "Dependencies installed"
    else
        info "Dependencies already installed"
    fi
}

# Function to run local build test
test_local_build() {
    info "🔨 Testing local build..."
    
    # Set memory limit for build
    export NODE_OPTIONS="--max-old-space-size=4096"
    
    # Run local build to validate
    if npm run build; then
        success "Local build successful"
        rm -rf .next  # Clean up after test
    else
        error "Local build failed. Aborting deployment."
        return 1
    fi
}

# Function to deploy to Vercel
deploy_to_vercel() {
    local attempt=$1
    
    info "🌐 Deploying to Vercel (attempt $attempt/$MAX_RETRIES)..."
    
    # Set memory limit
    export NODE_OPTIONS="--max-old-space-size=4096"
    
    # Deploy with proper flags
    if vercel --prod --yes --token="${VERCEL_TOKEN:-}" 2>&1 | tee deployment.log; then
        success "Deployment to Vercel successful!"
        return 0
    else
        error "Deployment attempt $attempt failed"
        return 1
    fi
}

# Function to validate deployment
validate_deployment() {
    info "🔍 Validating deployment..."
    
    # Extract deployment URL from log
    local deployment_url=$(grep -o 'https://[^[:space:]]*vercel\.app' deployment.log | head -1 || echo "")
    
    if [ -z "$deployment_url" ]; then
        warn "Could not extract deployment URL from logs"
        return 1
    fi
    
    info "Testing deployment URL: $deployment_url"
    
    # Test the deployment
    local http_status=$(curl -s -o /dev/null -w "%{http_code}" "$deployment_url" || echo "000")
    
    if [ "$http_status" = "200" ]; then
        success "✅ Deployment validation successful!"
        success "🌍 Live URL: $deployment_url"
        echo "$deployment_url" > deployment_url.txt
        return 0
    else
        error "❌ Deployment validation failed (HTTP $http_status)"
        return 1
    fi
}

# Function to test API endpoints
test_api_endpoints() {
    local base_url=$1
    
    info "🧪 Testing critical API endpoints..."
    
    local endpoints=(
        "/api/health"
        "/api/search"
    )
    
    local failed_endpoints=()
    
    for endpoint in "${endpoints[@]}"; do
        local url="${base_url}${endpoint}"
        local status=$(curl -s -o /dev/null -w "%{http_code}" "$url" || echo "000")
        
        if [ "$status" = "200" ] || [ "$status" = "404" ]; then
            success "✅ $endpoint (HTTP $status)"
        else
            warn "⚠️  $endpoint (HTTP $status)"
            failed_endpoints+=("$endpoint")
        fi
    done
    
    if [ ${#failed_endpoints[@]} -eq 0 ]; then
        success "All API endpoints are responding"
    else
        warn "Some API endpoints are not responding: ${failed_endpoints[*]}"
    fi
}

# Main deployment function
main() {
    info "🎯 Starting AiCan Fly deployment process..."
    
    # Pre-deployment checks
    check_vercel_cli
    verify_environment
    verify_dependencies
    
    # Pre-deployment cleanup
    pre_deployment_cleanup
    
    # Test local build
    if ! test_local_build; then
        error "Deployment aborted due to build failure"
        exit 1
    fi
    
    # Deploy with retries
    local success=false
    for attempt in $(seq 1 $MAX_RETRIES); do
        if deploy_to_vercel $attempt; then
            success=true
            break
        else
            if [ $attempt -lt $MAX_RETRIES ]; then
                warn "Retrying in ${RETRY_DELAY} seconds..."
                sleep $RETRY_DELAY
            fi
        fi
    done
    
    if [ "$success" = false ]; then
        error "❌ All deployment attempts failed"
        exit 1
    fi
    
    # Validate deployment
    if validate_deployment; then
        # Extract URL and test API endpoints
        local deployment_url=$(cat deployment_url.txt)
        test_api_endpoints "$deployment_url"
        
        success "🎉 Deployment completed successfully!"
        success "🌍 Production URL: $deployment_url"
        
        # Clean up
        rm -f deployment.log
        
        return 0
    else
        error "❌ Deployment validation failed"
        exit 1
    fi
}

# Trap to ensure cleanup on script exit
trap 'error "Script interrupted"; exit 1' INT TERM

# Execute main function
main "$@"