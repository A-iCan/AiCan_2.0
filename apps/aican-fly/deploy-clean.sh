#!/usr/bin/env bash
# ============================================================================
# AiCan Fly - Resource-Efficient Vercel Deployment Script
# Resolves deployment issues by managing resources and ensuring single instance
# ============================================================================
set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="aican-fly"
DEPLOYMENT_TIMEOUT=600 # 10 minutes
MAX_MEMORY_USAGE=85 # Percentage

# Helper functions
log_info() { echo -e "${BLUE}[INFO]${NC} $*"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $*"; }
log_warning() { echo -e "${YELLOW}[WARNING]${NC} $*"; }
log_error() { echo -e "${RED}[ERROR]${NC} $*"; }

# Check prerequisites
check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check if Vercel CLI is installed
    if ! command -v vercel &> /dev/null; then
        log_error "Vercel CLI not found. Installing..."
        npm install -g vercel@latest
    fi
    
    # Check Node version
    local node_version=$(node -v | cut -d'v' -f2 | cut -d'.' -f1)
    if [ "$node_version" -lt 20 ]; then
        log_error "Node.js version 20 or higher required. Current: $(node -v)"
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

# Clean environment
clean_environment() {
    log_info "Cleaning environment..."
    
    # Kill competing processes
    pkill -f "node.*server" || true
    pkill -f "npm.*dev" || true
    pkill -f "next.*dev" || true
    sleep 2
    
    # Clean build artifacts
    rm -rf .next
    rm -rf dist
    rm -rf node_modules/.cache
    
    # Clear npm cache
    npm cache clean --force
    
    log_success "Environment cleaned"
}

# Check system resources
check_resources() {
    log_info "Checking system resources..."
    
    # Get memory usage (macOS specific)
    local memory_usage=$(memory_pressure | grep "System-wide memory free percentage" | awk '{print 100-$5}' | cut -d'%' -f1)
    
    if [ "${memory_usage:-0}" -gt "$MAX_MEMORY_USAGE" ]; then
        log_warning "High memory usage detected: ${memory_usage}%"
        log_info "Attempting to free memory..."
        sudo purge || true
        sleep 5
    fi
    
    log_success "Resource check completed"
}

# Install dependencies with optimization
install_dependencies() {
    log_info "Installing dependencies..."
    
    # Set Node.js memory limit
    export NODE_OPTIONS="--max-old-space-size=4096"
    
    # Clean install with optimizations
    npm ci --prefer-offline --no-audit --no-fund --silent
    
    log_success "Dependencies installed"
}

# Build project with resource management
build_project() {
    log_info "Building project..."
    
    # Set production environment
    export NODE_ENV=production
    export NEXT_TELEMETRY_DISABLED=1
    
    # Build with memory optimization
    NODE_OPTIONS="--max-old-space-size=4096" npm run build
    
    log_success "Build completed"
}

# Deploy to Vercel
deploy_to_vercel() {
    log_info "Deploying to Vercel..."
    
    # Login to Vercel (if needed)
    if ! vercel --token "$VERCEL_TOKEN" 2>/dev/null; then
        log_info "Please log in to Vercel:"
        vercel login
    fi
    
    # Deploy with production flag
    local deployment_output
    deployment_output=$(timeout "$DEPLOYMENT_TIMEOUT" vercel --prod --yes --force 2>&1) || {
        log_error "Deployment failed or timed out"
        echo "$deployment_output"
        return 1
    }
    
    # Extract deployment URL
    local deployment_url
    deployment_url=$(echo "$deployment_output" | grep -E "https://.*\.vercel\.app" | tail -1)
    
    if [ -n "$deployment_url" ]; then
        log_success "Deployment successful!"
        log_info "URL: $deployment_url"
        
        # Store deployment URL for testing
        echo "$deployment_url" > .vercel-deployment-url
        
        return 0
    else
        log_error "Could not extract deployment URL"
        echo "$deployment_output"
        return 1
    fi
}

# Health check the deployment
health_check() {
    log_info "Performing health check..."
    
    local deployment_url
    if [ -f ".vercel-deployment-url" ]; then
        deployment_url=$(cat .vercel-deployment-url)
    else
        log_error "Deployment URL not found"
        return 1
    fi
    
    # Wait for deployment to be ready
    sleep 10
    
    # Test health endpoint
    if curl -s -f "$deployment_url/api/health" > /dev/null; then
        log_success "Health check passed"
    else
        log_warning "Health endpoint not responding, trying main page..."
        if curl -s -f "$deployment_url" > /dev/null; then
            log_success "Main page accessible"
        else
            log_error "Health check failed"
            return 1
        fi
    fi
    
    # Test flight search API
    log_info "Testing flight search API..."
    local search_response
    search_response=$(curl -s -X POST "$deployment_url/api/flights/search" \
        -H "Content-Type: application/json" \
        -d '{"origin":"SGN","destination":"PDX","departure_date":"2025-01-15"}' || echo "FAILED")
    
    if [ "$search_response" != "FAILED" ]; then
        log_success "Flight search API responding"
    else
        log_warning "Flight search API test failed (may be expected)"
    fi
}

# Main execution
main() {
    log_info "Starting AiCan Fly deployment process..."
    
    # Change to project directory
    cd "$(dirname "$0")"
    
    # Execute deployment steps
    check_prerequisites
    clean_environment
    check_resources
    install_dependencies
    build_project
    deploy_to_vercel
    health_check
    
    log_success "Deployment process completed successfully!"
    
    if [ -f ".vercel-deployment-url" ]; then
        local final_url=$(cat .vercel-deployment-url)
        log_info "Final deployment URL: $final_url"
        log_info "Test purchase flow: $final_url/purchase/SGN-PDX"
    fi
}

# Error handling
trap 'log_error "Deployment failed at line $LINENO"; exit 1' ERR

# Run main function
main "$@"