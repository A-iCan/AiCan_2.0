#!/bin/bash

# Tu Automation Framework - Deployment Module
# SOLID principles compliant deployment utilities
# Google/Meta inspired CI/CD deployment strategies

# Deployment interface (Interface Segregation Principle)
declare -A DEPLOYMENT_TARGETS
declare -A DEPLOYMENT_STATUS
declare -a DEPLOYMENT_STEPS

# Environment configuration (Dependency Inversion Principle)
init_deployment_config() {
    log "INFO" "🔧 Initializing deployment configuration"
    
    # Define deployment targets
    DEPLOYMENT_TARGETS[local]="localhost:3007"
    DEPLOYMENT_TARGETS[staging]="staging.aican-fly.com"
    DEPLOYMENT_TARGETS[production]="aican-fly.com"
    
    # Define deployment steps
    DEPLOYMENT_STEPS=(
        "validate_environment"
        "run_pre_deployment_tests"
        "build_application"
        "deploy_to_target"
        "run_post_deployment_tests"
        "update_monitoring"
        "notify_completion"
    )
    
    log "INFO" "✅ Deployment configuration initialized"
}

# Environment validator (Single Responsibility Principle)
validate_deployment_environment() {
    local target_env="$1"
    
    log "INFO" "🔍 Validating deployment environment: $target_env"
    
    case "$target_env" in
        "local")
            validate_local_environment
            ;;
        "staging")
            validate_staging_environment
            ;;
        "production")
            validate_production_environment
            ;;
        *)
            log "ERROR" "Unknown deployment target: $target_env"
            return 1
            ;;
    esac
}

# Local environment validation
validate_local_environment() {
    log "INFO" "🏠 Validating local development environment"
    
    # Check Node.js version
    if ! node --version | grep -E "v1[89]|v[2-9][0-9]" > /dev/null; then
        log "ERROR" "Node.js version 18+ required"
        return 1
    fi
    
    # Check npm dependencies
    if [[ ! -f package-lock.json ]] || [[ ! -d node_modules ]]; then
        log "INFO" "Installing npm dependencies"
        npm ci
    fi
    
    # Check environment variables
    if [[ ! -f .env.local ]]; then
        log "WARN" "Missing .env.local file"
        create_default_env_local
    fi
    
    # Check port availability
    if lsof -i:3007 > /dev/null 2>&1; then
        log "WARN" "Port 3007 already in use"
        kill_existing_processes
    fi
    
    log "INFO" "✅ Local environment validated"
}

# Staging environment validation
validate_staging_environment() {
    log "INFO" "🎭 Validating staging environment"
    
    # Check Vercel CLI
    if ! command -v vercel &> /dev/null; then
        log "INFO" "Installing Vercel CLI"
        npm install -g vercel
    fi
    
    # Check staging deployment configuration
    if [[ ! -f vercel.json ]]; then
        create_vercel_config "staging"
    fi
    
    log "INFO" "✅ Staging environment validated"
}

# Production environment validation
validate_production_environment() {
    log "INFO" "🏭 Validating production environment"
    
    # Strict validation for production
    if [[ ! -f .env.production ]]; then
        log "ERROR" "Missing .env.production file"
        return 1
    fi
    
    # Check for test/demo API keys
    if grep -q "sk_test_\\|pk_test_" .env.production; then
        log "ERROR" "Test API keys detected in production environment"
        return 1
    fi
    
    # Security check
    if grep -q "localhost\\|127.0.0.1\\|development" .env.production; then
        log "ERROR" "Development configuration detected in production"
        return 1
    fi
    
    log "INFO" "✅ Production environment validated"
}

# Build orchestrator (Open/Closed Principle)
build_application() {
    local target_env="$1"
    
    log "INFO" "🏗️ Building application for $target_env"
    
    # Set build environment
    export NODE_ENV="${target_env}"
    export NEXT_TELEMETRY_DISABLED=1
    
    # Clean previous builds
    rm -rf .next
    rm -rf out
    
    # Run build process
    case "$target_env" in
        "local")
            npm run dev &
            local dev_pid=$!
            sleep 10  # Allow dev server to start
            DEPLOYMENT_STATUS[build_pid]="$dev_pid"
            ;;
        "staging"|"production")
            if npm run build; then
                log "INFO" "✅ Build completed successfully"
            else
                log "ERROR" "❌ Build failed"
                return 1
            fi
            ;;
    esac
}

# Deployment executor (Strategy Pattern)
deploy_to_target() {
    local target_env="$1"
    
    log "INFO" "🚀 Deploying to $target_env"
    
    case "$target_env" in
        "local")
            deploy_local
            ;;
        "staging")
            deploy_staging
            ;;
        "production")
            deploy_production
            ;;
        *)
            log "ERROR" "Unknown deployment target: $target_env"
            return 1
            ;;
    esac
}

# Local deployment
deploy_local() {
    log "INFO" "🏠 Executing local deployment"
    
    # Start development server if not already running
    if [[ -z "${DEPLOYMENT_STATUS[build_pid]}" ]]; then
        PORT=3007 npm run dev &
        DEPLOYMENT_STATUS[build_pid]=$!
    fi
    
    # Wait for server to be ready
    local max_attempts=30
    local attempt=0
    
    while [[ $attempt -lt $max_attempts ]]; do
        if curl -s http://localhost:3007/api/health > /dev/null 2>&1; then
            log "INFO" "✅ Local deployment successful"
            DEPLOYMENT_STATUS[local]="active"
            return 0
        fi
        
        log "DEBUG" "Waiting for server to start... ($((attempt + 1))/$max_attempts)"
        sleep 2
        attempt=$((attempt + 1))
    done
    
    log "ERROR" "❌ Local deployment failed - server not responsive"
    return 1
}

# Staging deployment
deploy_staging() {
    log "INFO" "🎭 Executing staging deployment"
    
    # Deploy to Vercel staging
    if vercel --token "$VERCEL_TOKEN" --scope "$VERCEL_TEAM" --confirm; then
        local deployment_url=$(vercel --token "$VERCEL_TOKEN" ls --scope "$VERCEL_TEAM" | grep "staging" | head -n1 | awk '{print $2}')
        DEPLOYMENT_STATUS[staging]="$deployment_url"
        log "INFO" "✅ Staging deployment successful: $deployment_url"
        return 0
    else
        log "ERROR" "❌ Staging deployment failed"
        return 1
    fi
}

# Production deployment
deploy_production() {
    log "INFO" "🏭 Executing production deployment"
    
    # Final validation before production
    if ! validate_production_environment; then
        log "ERROR" "❌ Production validation failed"
        return 1
    fi
    
    # Deploy to production with extra safety
    log "WARN" "⚠️ Deploying to PRODUCTION - This action is irreversible"
    
    # Production deployment (implement based on your infrastructure)
    if vercel --prod --token "$VERCEL_TOKEN" --scope "$VERCEL_TEAM" --confirm; then
        DEPLOYMENT_STATUS[production]="active"
        log "INFO" "✅ Production deployment successful"
        
        # Post-production monitoring
        start_production_monitoring
        return 0
    else
        log "ERROR" "❌ Production deployment failed"
        return 1
    fi
}

# Monitoring setup (Single Responsibility Principle)
start_production_monitoring() {
    log "INFO" "📊 Starting production monitoring"
    
    # Health check monitoring
    cat > "$CONFIG_DIR/monitoring.sh" << 'EOF'
#!/bin/bash
while true; do
    if curl -s https://aican-fly.com/api/health | jq -e '.status == "healthy"' > /dev/null; then
        echo "$(date): ✅ Production health check passed"
    else
        echo "$(date): ❌ Production health check failed" >&2
        # Implement alerting here
    fi
    sleep 60
done
EOF
    
    chmod +x "$CONFIG_DIR/monitoring.sh"
    nohup "$CONFIG_DIR/monitoring.sh" > "$CONFIG_DIR/logs/monitoring.log" 2>&1 &
    
    log "INFO" "✅ Production monitoring active"
}

# Post-deployment testing
run_post_deployment_tests() {
    local target_env="$1"
    
    log "INFO" "🧪 Running post-deployment tests for $target_env"
    
    local target_url
    case "$target_env" in
        "local")
            target_url="http://localhost:3007"
            ;;
        "staging")
            target_url="https://${DEPLOYMENT_STATUS[staging]}"
            ;;
        "production")
            target_url="https://aican-fly.com"
            ;;
    esac
    
    # Basic smoke tests
    if curl -s --max-time 10 "$target_url/api/health" | jq -e '.status' > /dev/null; then
        log "INFO" "✅ Health check passed"
    else
        log "ERROR" "❌ Health check failed"
        return 1
    fi
    
    if curl -s --max-time 10 "$target_url" | grep -q "AiCan Fly"; then
        log "INFO" "✅ Frontend loading test passed"
    else
        log "ERROR" "❌ Frontend loading test failed"
        return 1
    fi
    
    log "INFO" "✅ Post-deployment tests completed"
}

# Rollback mechanism (Open/Closed Principle)
rollback_deployment() {
    local target_env="$1"
    local reason="${2:-Manual rollback}"
    
    log "WARN" "🔄 Rolling back deployment for $target_env"
    log "WARN" "Reason: $reason"
    
    case "$target_env" in
        "local")
            if [[ -n "${DEPLOYMENT_STATUS[build_pid]}" ]]; then
                kill "${DEPLOYMENT_STATUS[build_pid]}" 2>/dev/null || true
                unset DEPLOYMENT_STATUS[build_pid]
            fi
            ;;
        "staging"|"production")
            # Use Vercel rollback
            vercel rollback --token "$VERCEL_TOKEN" --scope "$VERCEL_TEAM" --confirm
            ;;
    esac
    
    log "INFO" "✅ Rollback completed"
}

# Main deployment orchestrator
execute_deployment() {
    local target_env="${1:-local}"
    
    log "INFO" "🎯 Starting deployment process for $target_env"
    
    # Initialize deployment
    init_deployment_config
    
    # Execute deployment steps
    for step in "${DEPLOYMENT_STEPS[@]}"; do
        log "INFO" "🔄 Executing step: $step"
        
        case "$step" in
            "validate_environment")
                if ! validate_deployment_environment "$target_env"; then
                    log "ERROR" "❌ Environment validation failed"
                    return 1
                fi
                ;;
            "run_pre_deployment_tests")
                if ! load_module "testing" && run_test_suite; then
                    log "WARN" "⚠️ Pre-deployment tests failed - proceeding with caution"
                fi
                ;;
            "build_application")
                if ! build_application "$target_env"; then
                    log "ERROR" "❌ Build failed"
                    return 1
                fi
                ;;
            "deploy_to_target")
                if ! deploy_to_target "$target_env"; then
                    log "ERROR" "❌ Deployment failed"
                    rollback_deployment "$target_env" "Deployment failure"
                    return 1
                fi
                ;;
            "run_post_deployment_tests")
                if ! run_post_deployment_tests "$target_env"; then
                    log "ERROR" "❌ Post-deployment tests failed"
                    rollback_deployment "$target_env" "Post-deployment test failure"
                    return 1
                fi
                ;;
            "update_monitoring")
                if [[ "$target_env" == "production" ]]; then
                    start_production_monitoring
                fi
                ;;
            "notify_completion")
                log "INFO" "🎉 Deployment to $target_env completed successfully"
                ;;
        esac
        
        log "INFO" "✅ Step completed: $step"
    done
    
    log "INFO" "🚀 Deployment process completed successfully"
    return 0
}

# Utility functions
create_default_env_local() {
    cat > .env.local << 'EOF'
# AiCan Fly Local Development Configuration
NEXT_PUBLIC_APP_URL=http://localhost:3007
NEXT_PUBLIC_DUFFEL_API_URL=https://api.duffel.com
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_test_placeholder
STRIPE_SECRET_KEY=sk_test_placeholder
DUFFEL_API_TOKEN=duffel_test_placeholder
WEBHOOK_SECRET=whsec_placeholder
NODE_ENV=development
EOF
    
    log "INFO" "✅ Default .env.local created"
}

create_vercel_config() {
    local env="$1"
    
    cat > vercel.json << EOF
{
  "version": 2,
  "builds": [
    {
      "src": "package.json",
      "use": "@vercel/next"
    }
  ],
  "routes": [
    {
      "src": "/(.*)",
      "dest": "/\$1"
    }
  ],
  "env": {
    "NODE_ENV": "$env"
  }
}
EOF
    
    log "INFO" "✅ Vercel configuration created for $env"
}

kill_existing_processes() {
    local processes=$(lsof -ti:3007)
    if [[ -n "$processes" ]]; then
        echo "$processes" | xargs kill -9 2>/dev/null || true
        log "INFO" "✅ Existing processes on port 3007 terminated"
    fi
}

# Export functions for external use
export -f execute_deployment
export -f validate_deployment_environment
export -f build_application
export -f deploy_to_target
export -f rollback_deployment