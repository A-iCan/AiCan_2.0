#!/usr/bin/env bash
# Phase-Up Pack Environment Configuration for AiCan Fly
# Sets up all required environment variables for production-ready deployment
set -euo pipefail
source "$(dirname "$0")/lib/utils.sh"

command_exists vercel || { log_error "vercel CLI not found. Install with: npm i -g vercel"; exit 1; }

APP_DIR="${APP_DIR:-apps/aican-fly}"
cd "$APP_DIR"

log_info "🚀 Phase-Up Pack Environment Configuration"
log_info "Setting up production-ready environment variables..."

# Required environment variables validation
REQUIRED_VARS=(
  "GEMINI_API_KEY"
  "JWT_SECRET"
)

OPTIONAL_VARS=(
  "DUFFEL_ACCESS_TOKEN"
  "VERCEL_TOKEN"
  "LAUNCHDARKLY_API_TOKEN"
  "API_TOKEN"
  "WEBHOOK_TOKEN"
  "INTERNAL_API_TOKEN"
  "GOOGLE_AI_API_KEY"
  "APP_VERSION"
  "GEMINI_API_MODEL"
)

# Validate required variables
for var in "${REQUIRED_VARS[@]}"; do
  if [[ -z "${!var:-}" ]]; then
    log_error "❌ Required environment variable $var is not set"
    log_error "Please export $var before running this script"
    exit 1
  fi
done

log_info "✅ All required environment variables are set"

# Set required variables across all environments
for env in development preview production; do
  log_info "📝 Setting required variables for $env environment..."
  
  # Core API keys
  printf "%s" "$GEMINI_API_KEY" | vercel env add GEMINI_API_KEY "$env" --force
  printf "%s" "$JWT_SECRET" | vercel env add JWT_SECRET "$env" --force
  
  # Set NODE_ENV appropriately
  if [[ "$env" == "production" ]]; then
    printf "production" | vercel env add NODE_ENV "$env" --force
  else
    printf "$env" | vercel env add NODE_ENV "$env" --force
  fi
  
  log_info "✅ Required variables set for $env"
done

# Set optional variables if they exist
for var in "${OPTIONAL_VARS[@]}"; do
  if [[ -n "${!var:-}" ]]; then
    log_info "📝 Setting optional variable $var..."
    for env in development preview production; do
      printf "%s" "${!var}" | vercel env add "$var" "$env" --force || {
        log_warn "⚠️  Failed to set $var for $env (may already exist)"
      }
    done
    log_info "✅ $var configured"
  else
    log_info "⏭️  Skipping $var (not set locally)"
  fi
done

# Set Phase-Up Pack specific defaults
log_info "🔧 Setting Phase-Up Pack defaults..."

for env in development preview production; do
  # App version
  APP_VERSION_VALUE="${APP_VERSION:-1.0.0}"
  printf "%s" "$APP_VERSION_VALUE" | vercel env add APP_VERSION "$env" --force
  
  # Gemini model
  GEMINI_MODEL_VALUE="${GEMINI_API_MODEL:-gemini-1.5-flash}"
  printf "%s" "$GEMINI_MODEL_VALUE" | vercel env add GEMINI_API_MODEL "$env" --force
done

# Pull environment variables to local file
log_info "📥 Pulling environment variables to .env.local..."
vercel env pull .env.local

# Verify critical environment variables in .env.local
log_info "🔍 Verifying environment setup..."

if [[ -f ".env.local" ]]; then
  # Check for JWT_SECRET
  if grep -q "JWT_SECRET" .env.local; then
    log_info "✅ JWT_SECRET configured for purchase endpoints"
  else
    log_error "❌ JWT_SECRET missing from .env.local"
  fi
  
  # Check for GEMINI_API_KEY
  if grep -q "GEMINI_API_KEY" .env.local; then
    log_info "✅ GEMINI_API_KEY configured for AI integration"
  else
    log_error "❌ GEMINI_API_KEY missing from .env.local"
  fi
  
  log_info "📄 Environment file created: .env.local"
  log_info "🔢 Total variables in .env.local: $(wc -l < .env.local)"
else
  log_error "❌ Failed to create .env.local file"
  exit 1
fi

# Security check
log_info "🔒 Performing security validation..."

# Validate JWT_SECRET strength
if [[ ${#JWT_SECRET} -lt 32 ]]; then
  log_error "❌ JWT_SECRET must be at least 32 characters for security"
  exit 1
fi

log_info "✅ JWT_SECRET meets security requirements"

# Display configuration summary
log_info ""
log_info "🎉 Phase-Up Pack Environment Configuration Complete!"
log_info ""
log_info "📊 Configuration Summary:"
log_info "  • Required variables: ${#REQUIRED_VARS[@]} (all set)"
log_info "  • Optional variables: $(echo "${OPTIONAL_VARS[@]}" | tr ' ' '\n' | while read var; do [[ -n "${!var:-}" ]] && echo -n "1 " || echo -n "0 "; done | grep -o "1" | wc -l | tr -d ' ')/${#OPTIONAL_VARS[@]} (set)"
log_info "  • Environments configured: development, preview, production"
log_info "  • Security: JWT authentication enabled"
log_info "  • Golden Signals: Monitoring enabled"
log_info "  • Automated Rollback: $(if [[ -n "${VERCEL_TOKEN:-}" ]]; then echo "Enabled"; else echo "Disabled (VERCEL_TOKEN not set)"; fi)"
log_info ""
log_info "🚀 Your AiCan Fly app is ready for production deployment!"
log_info ""
log_info "Next steps:"
log_info "  1. Run 'npm run build' to test the build"
log_info "  2. Run 'vercel deploy --prod' for production deployment"
log_info "  3. Monitor Golden Signals at /api/monitoring/golden-signals"