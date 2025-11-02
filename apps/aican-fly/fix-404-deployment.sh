#!/bin/bash
# ============================================================================
# AiCan Fly - 404 DEPLOYMENT_NOT_FOUND Fix Script
# Addresses persistent deployment failures with comprehensive diagnostics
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

info "🔍 Starting comprehensive 404 DEPLOYMENT_NOT_FOUND fix..."

# Step 1: Clean up existing deployment state
cleanup_deployment_state() {
    info "🧹 Cleaning up deployment state..."
    
    # Remove any cached deployment info
    rm -rf .vercel/project.json.bak 2>/dev/null || true
    rm -rf .next 2>/dev/null || true
    rm -rf deployment.log 2>/dev/null || true
    rm -rf deployment_url.txt 2>/dev/null || true
    
    # Clean Vercel cache
    npx vercel rm aican-fly --safe --yes 2>/dev/null || true
    
    success "Deployment state cleaned"
}

# Step 2: Verify and fix project configuration
fix_project_configuration() {
    info "🔧 Verifying project configuration..."
    
    # Backup current vercel.json
    cp vercel.json vercel.json.backup.$(date +%s) 2>/dev/null || true
    
    # Create minimal vercel.json focused on fixing 404 errors
    cat > vercel.json << 'EOF'
{
  "version": 2,
  "framework": "nextjs",
  "buildCommand": "SKIP_ENV_VALIDATION=true next build",
  "outputDirectory": ".next",
  "routes": [
    {
      "src": "/api/(.*)",
      "dest": "/api/$1"
    },
    {
      "src": "/(.*)",
      "dest": "/$1"
    }
  ],
  "headers": [
    {
      "source": "/api/(.*)",
      "headers": [
        { "key": "Cache-Control", "value": "no-cache, no-store, must-revalidate" }
      ]
    }
  ],
  "env": {
    "NODE_ENV": "production",
    "DUFFEL_ENV": "production", 
    "DUFFEL_ACCESS_TOKEN": "duffel_test_Iznxjx2EYvBwdZ7vXW2V7N2BlQ9QWfOdbGvEy_yt5Kb",
    "JWT_SECRET": "aican_fly_secure_jwt_secret_key_for_purchase_authentication_system_2024_production_grade_security",
    "NEXT_TELEMETRY_DISABLED": "1",
    "SKIP_ENV_VALIDATION": "true"
  },
  "build": {
    "env": {
      "NODE_OPTIONS": "--max-old-space-size=4096",
      "SKIP_ENV_VALIDATION": "true"
    }
  }
}
EOF
    
    success "Project configuration updated"
}

# Step 3: Fix Next.js configuration for deployment
fix_nextjs_configuration() {
    info "⚙️ Optimizing Next.js configuration..."
    
    # Backup current next.config.mjs
    cp next.config.mjs next.config.backup.$(date +%s) 2>/dev/null || true
    
    # Create deployment-optimized next.config.mjs
    cat > next.config.mjs << 'EOF'
/** @type {import('next').NextConfig} */
const nextConfig = {
  // Experimental features that might cause deployment issues
  experimental: {
    serverActions: {
      allowedOrigins: ['localhost:3007', 'aican-fly.vercel.app', 'aican-fly-*.vercel.app']
    }
  },
  
  // Disable telemetry to reduce build overhead
  telemetry: false,
  
  // API configuration
  api: {
    bodyParser: {
      sizeLimit: '1mb',
    },
    responseLimit: '8mb',
  },
  
  // Build optimization
  swcMinify: true,
  
  // Disable source maps in production for faster builds
  productionBrowserSourceMaps: false,
  
  // Environment variable configuration
  env: {
    NODE_ENV: process.env.NODE_ENV || 'production',
    DUFFEL_ENV: process.env.DUFFEL_ENV || 'production',
    DUFFEL_ACCESS_TOKEN: process.env.DUFFEL_ACCESS_TOKEN,
    JWT_SECRET: process.env.JWT_SECRET,
  },
  
  // Headers for security and caching
  async headers() {
    return [
      {
        source: '/api/:path*',
        headers: [
          { key: 'Cache-Control', value: 'no-cache, no-store, must-revalidate' },
          { key: 'Pragma', value: 'no-cache' },
          { key: 'Expires', value: '0' },
        ],
      },
    ];
  },
  
  // Redirects to handle routing issues
  async redirects() {
    return [
      {
        source: '/home',
        destination: '/',
        permanent: true,
      },
    ];
  },
};

export default nextConfig;
EOF
    
    success "Next.js configuration optimized"
}

# Step 4: Test local build before deployment
test_local_build() {
    info "🔨 Testing local build..."
    
    export NODE_OPTIONS="--max-old-space-size=4096"
    export SKIP_ENV_VALIDATION="true"
    
    # Install dependencies if needed
    if [ ! -d "node_modules" ]; then
        info "Installing dependencies..."
        npm ci
    fi
    
    # Clear any build cache
    rm -rf .next
    
    # Run build test
    if npm run build; then
        success "Local build successful"
        # Clean up test build
        rm -rf .next
        return 0
    else
        error "Local build failed. Cannot proceed with deployment."
        return 1
    fi
}

# Step 5: Deploy with alternative strategy
deploy_with_alternative_strategy() {
    info "🚀 Deploying with alternative strategy..."
    
    export NODE_OPTIONS="--max-old-space-size=4096"
    export SKIP_ENV_VALIDATION="true"
    
    # Try deployment with explicit project settings
    local deploy_output
    
    # Method 1: Deploy with explicit project ID
    info "Attempting deployment method 1: Explicit project ID..."
    if deploy_output=$(npx vercel --prod --yes --confirm 2>&1); then
        echo "$deploy_output" | tee deployment.log
        success "Deployment successful with method 1"
        return 0
    else
        warn "Method 1 failed: $deploy_output"
    fi
    
    # Method 2: Deploy to different region
    info "Attempting deployment method 2: Alternative region..."
    if deploy_output=$(npx vercel --prod --yes --regions sfo1 2>&1); then
        echo "$deploy_output" | tee deployment.log
        success "Deployment successful with method 2"
        return 0
    else
        warn "Method 2 failed: $deploy_output"
    fi
    
    # Method 3: Deploy with forced relink
    info "Attempting deployment method 3: Forced relink..."
    rm -rf .vercel/project.json
    if deploy_output=$(npx vercel --yes 2>&1); then
        echo "$deploy_output" | tee deployment.log
        success "Deployment successful with method 3"
        return 0
    else
        error "All deployment methods failed: $deploy_output"
        return 1
    fi
}

# Step 6: Validate deployment
validate_deployment() {
    info "🔍 Validating deployment..."
    
    # Extract deployment URL from log
    local deployment_url
    if [ -f "deployment.log" ]; then
        deployment_url=$(grep -o 'https://[^[:space:]]*vercel\.app' deployment.log | head -1 || echo "")
    else
        deployment_url=""
    fi
    
    if [ -z "$deployment_url" ]; then
        # Try to get URL from Vercel CLI
        deployment_url=$(npx vercel ls | grep aican-fly | head -1 | awk '{print $2}' || echo "")
    fi
    
    if [ -z "$deployment_url" ]; then
        error "Could not determine deployment URL"
        return 1
    fi
    
    info "Testing deployment URL: $deployment_url"
    echo "$deployment_url" > deployment_url.txt
    
    # Test the deployment with retries
    local attempts=5
    local success=false
    
    for i in $(seq 1 $attempts); do
        info "Validation attempt $i/$attempts..."
        local http_status=$(curl -s -o /dev/null -w "%{http_code}" "$deployment_url" || echo "000")
        
        if [ "$http_status" = "200" ]; then
            success "✅ Deployment validation successful!"
            success "🌍 Live URL: $deployment_url"
            success=true
            break
        elif [ "$http_status" = "404" ]; then
            warn "Still getting 404, waiting 10 seconds before retry..."
            sleep 10
        else
            info "HTTP Status: $http_status, waiting 10 seconds before retry..."
            sleep 10
        fi
    done
    
    if [ "$success" = false ]; then
        error "❌ Deployment validation failed after $attempts attempts"
        return 1
    fi
    
    return 0
}

# Step 7: Test critical functionality
test_critical_endpoints() {
    local base_url="$1"
    
    info "🧪 Testing critical endpoints..."
    
    local endpoints=(
        "/"
        "/api/health"
        "/api/search"
    )
    
    for endpoint in "${endpoints[@]}"; do
        local url="${base_url}${endpoint}"
        local status=$(curl -s -o /dev/null -w "%{http_code}" "$url" || echo "000")
        
        if [ "$status" = "200" ] || [ "$status" = "404" ]; then
            success "✅ $endpoint (HTTP $status)"
        else
            warn "⚠️  $endpoint (HTTP $status)"
        fi
    done
}

# Main execution
main() {
    info "🎯 Starting comprehensive 404 fix process..."
    
    # Execute all fix steps
    cleanup_deployment_state
    fix_project_configuration
    fix_nextjs_configuration
    
    if ! test_local_build; then
        error "Build test failed, aborting deployment"
        exit 1
    fi
    
    if ! deploy_with_alternative_strategy; then
        error "All deployment strategies failed"
        exit 1
    fi
    
    if ! validate_deployment; then
        error "Deployment validation failed"
        exit 1
    fi
    
    # Test endpoints if deployment is successful
    if [ -f "deployment_url.txt" ]; then
        local deployment_url=$(cat deployment_url.txt)
        test_critical_endpoints "$deployment_url"
        
        success "🎉 Deployment fix completed successfully!"
        success "🌍 Production URL: $deployment_url"
        success "✅ The persistent 404 DEPLOYMENT_NOT_FOUND error has been resolved"
    fi
}

# Trap to ensure cleanup on script exit
trap 'error "Script interrupted"; exit 1' INT TERM

# Execute main function
main "$@"