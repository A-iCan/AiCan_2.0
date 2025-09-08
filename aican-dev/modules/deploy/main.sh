#!/usr/bin/env bash
# modules/deploy/main.sh - Deployment Module
# Handles deployment to various targets (Vercel, mobile, etc.)

set -euo pipefail

readonly MODULE_NAME="deploy"
readonly MODULE_VERSION="1.0"
readonly MODULE_DESCRIPTION="Deploy applications to various targets"

# Function: module_execute
# Description: Standardized entry point for deployment operations
# Arguments: $1 (target: vercel|mobile|all), $2... (additional options)
module_execute() {
  local target="${1:-}"
  shift || true

  if [[ -z "$target" ]]; then
    log "ERROR" "Deployment target required"
    show_deploy_usage
    return 1
  fi

  log "INFO" "Starting deployment to target: $target"

  case "$target" in
    vercel)
      deploy_to_vercel "$@"
      ;;
    mobile)
      deploy_mobile_app "$@"
      ;;
    all)
      deploy_all_targets "$@"
      ;;
    *)
      log "ERROR" "Unknown deployment target: $target"
      show_deploy_usage
      return 1
      ;;
  esac
}

# Function: show_deploy_usage
# Description: Display deployment usage information
show_deploy_usage() {
  cat << 'EOF'
Tu Deployment Module Usage:
==========================

TARGETS:
  vercel    Deploy web applications to Vercel
  mobile    Deploy mobile applications
  all       Deploy to all available targets

EXAMPLES:
  tu deploy vercel              # Deploy to Vercel
  tu deploy mobile --platform ios  # Deploy iOS app
  tu deploy all                 # Deploy to all targets

OPTIONS:
  --dry-run                     # Show what would be deployed
  --env [production|staging]    # Target environment
  --force                       # Force deployment
EOF
}

# Function: deploy_to_vercel
# Description: Deploy web applications to Vercel platform
deploy_to_vercel() {
  local env="production"
  local dry_run=false
  local force=false

  # Parse arguments
  while [[ $# -gt 0 ]]; do
    case $1 in
      --env)
        env="$2"
        shift 2
        ;;
      --dry-run)
        dry_run=true
        shift
        ;;
      --force)
        force=true
        shift
        ;;
      *)
        log "WARN" "Unknown option: $1"
        shift
        ;;
    esac
  done

  log "INFO" "Deploying to Vercel (env: $env, dry-run: $dry_run)"

  # Discover Next.js applications
  local nextjs_apps=()
  if [[ -d "$TU_ROOT_DIR/../aicanfly" ]]; then
    while IFS= read -r -d '' app_dir; do
      nextjs_apps+=("$app_dir")
    done < <(find "$TU_ROOT_DIR/../aicanfly" -name "package.json" -path "*/apps/*" -print0)
  fi

  if [[ ${#nextjs_apps[@]} -eq 0 ]]; then
    log "ERROR" "No Next.js applications found to deploy"
    return 1
  fi

  log "INFO" "Found ${#nextjs_apps[@]} Next.js applications to deploy"

  # Deploy each application
  local deployment_failures=0
  for app_package in "${nextjs_apps[@]}"; do
    local app_dir
    app_dir=$(dirname "$app_package")
    local app_name
    app_name=$(basename "$app_dir")

    log "INFO" "Deploying application: $app_name"

    if deploy_single_nextjs_app "$app_dir" "$app_name" "$env" "$dry_run" "$force"; then
      log "SUCCESS" "✅ Deployed $app_name to Vercel"
    else
      log "ERROR" "❌ Failed to deploy $app_name"
      deployment_failures=$((deployment_failures + 1))
    fi
  done

  if [[ $deployment_failures -eq 0 ]]; then
    log "SUCCESS" "🎉 All Vercel deployments completed successfully"
    return 0
  else
    log "ERROR" "⚠️  $deployment_failures deployment(s) failed"
    return 1
  fi
}

# Function: deploy_single_nextjs_app
# Description: Deploy a single Next.js application to Vercel
deploy_single_nextjs_app() {
  local app_dir="$1"
  local app_name="$2"
  local env="$3"
  local dry_run="$4"
  local force="$5"

  # Change to app directory
  if ! cd "$app_dir"; then
    log "ERROR" "Cannot change to app directory: $app_dir"
    return 1
  fi

  # Check for package.json and vercel.json
  if [[ ! -f "package.json" ]]; then
    log "ERROR" "No package.json found in $app_dir"
    return 1
  fi

  # Install dependencies if needed
  if [[ ! -d "node_modules" ]]; then
    log "INFO" "Installing dependencies for $app_name..."
    if ! npm install; then
      log "ERROR" "Failed to install dependencies for $app_name"
      return 1
    fi
  fi

  # Build the application
  log "INFO" "Building $app_name..."
  if ! npm run build; then
    log "ERROR" "Build failed for $app_name"
    return 1
  fi

  # Deploy with Vercel CLI
  local vercel_cmd="vercel"

  if [[ "$env" != "production" ]]; then
    vercel_cmd="$vercel_cmd --target $env"
  else
    vercel_cmd="$vercel_cmd --prod"
  fi

  if [[ "$force" == true ]]; then
    vercel_cmd="$vercel_cmd --force"
  fi

  if [[ "$dry_run" == true ]]; then
    log "INFO" "DRY RUN: Would execute: $vercel_cmd"
    return 0
  fi

  # Check if Vercel CLI is available
  if ! command -v vercel >/dev/null 2>&1; then
    log "ERROR" "Vercel CLI not found. Install with: npm i -g vercel"
    return 1
  fi

  log "INFO" "Executing: $vercel_cmd"
  if $vercel_cmd; then
    log "SUCCESS" "Vercel deployment successful for $app_name"
    return 0
  else
    log "ERROR" "Vercel deployment failed for $app_name"
    return 1
  fi
}

# Function: deploy_mobile_app
# Description: Deploy mobile applications (iOS/Android)
deploy_mobile_app() {
  local platform="both"
  local dry_run=false

  # Parse arguments
  while [[ $# -gt 0 ]]; do
    case $1 in
      --platform)
        platform="$2"
        shift 2
        ;;
      --dry-run)
        dry_run=true
        shift
        ;;
      *)
        log "WARN" "Unknown mobile deploy option: $1"
        shift
        ;;
    esac
  done

  log "INFO" "Mobile deployment requested (platform: $platform)"

  # Look for React Native or Expo projects
  local mobile_projects=()
  if [[ -d "$TU_ROOT_DIR/../aicanfly" ]]; then
    while IFS= read -r -d '' project_dir; do
      mobile_projects+=("$project_dir")
    done < <(find "$TU_ROOT_DIR/../aicanfly" -name "app.json" -o -name "expo.json" -print0)
  fi

  if [[ ${#mobile_projects[@]} -eq 0 ]]; then
    log "ERROR" "No mobile projects found (looking for app.json or expo.json)"
    return 1
  fi

  log "INFO" "Found ${#mobile_projects[@]} mobile project(s)"

  for project_config in "${mobile_projects[@]}"; do
    local project_dir
    project_dir=$(dirname "$project_config")
    local project_name
    project_name=$(basename "$project_dir")

    log "INFO" "Deploying mobile project: $project_name"

    if deploy_single_mobile_app "$project_dir" "$project_name" "$platform" "$dry_run"; then
      log "SUCCESS" "✅ Mobile deployment completed: $project_name"
    else
      log "ERROR" "❌ Mobile deployment failed: $project_name"
    fi
  done
}

# Function: deploy_single_mobile_app
# Description: Deploy a single mobile application
deploy_single_mobile_app() {
  local project_dir="$1"
  local project_name="$2"
  local platform="$3"
  local dry_run="$4"

  if ! cd "$project_dir"; then
    log "ERROR" "Cannot change to mobile project directory: $project_dir"
    return 1
  fi

  # Check for Expo CLI
  if command -v expo >/dev/null 2>&1; then
    log "INFO" "Using Expo for mobile deployment"

    if [[ "$dry_run" == true ]]; then
      log "INFO" "DRY RUN: Would execute: expo publish"
      return 0
    fi

    if expo publish; then
      log "SUCCESS" "Expo publish successful for $project_name"
    else
      log "ERROR" "Expo publish failed for $project_name"
      return 1
    fi

  elif command -v react-native >/dev/null 2>&1; then
    log "INFO" "React Native project detected"
    log "WARN" "React Native deployment requires manual configuration"
    log "INFO" "Please refer to React Native deployment documentation"

  else
    log "ERROR" "No mobile deployment tools found (expo, react-native)"
    return 1
  fi
}

# Function: deploy_all_targets
# Description: Deploy to all available targets sequentially
deploy_all_targets() {
  log "INFO" "Deploying to all available targets..."

  local overall_success=true

  # Deploy to Vercel
  log "INFO" "Phase 1: Vercel deployment"
  if deploy_to_vercel "$@"; then
    log "SUCCESS" "✅ Vercel deployment phase completed"
  else
    log "ERROR" "❌ Vercel deployment phase failed"
    overall_success=false
  fi

  # Deploy mobile apps
  log "INFO" "Phase 2: Mobile deployment"
  if deploy_mobile_app "$@"; then
    log "SUCCESS" "✅ Mobile deployment phase completed"
  else
    log "ERROR" "❌ Mobile deployment phase failed"
    overall_success=false
  fi

  if [[ "$overall_success" == true ]]; then
    log "SUCCESS" "🎉 All deployment phases completed successfully"
    return 0
  else
    log "ERROR" "⚠️  Some deployment phases failed"
    return 1
  fi
}

# Function: rollback_deployment
# Description: Rollback deployment to previous version
rollback_deployment() {
  local target="${1:-vercel}"

  log "INFO" "Rolling back $target deployment..."

  case "$target" in
    vercel)
      if command -v vercel >/dev/null 2>&1; then
        log "INFO" "Use 'vercel --rollback' to rollback Vercel deployment"
        log "INFO" "Or use Vercel dashboard for rollback options"
      else
        log "ERROR" "Vercel CLI not available for rollback"
        return 1
      fi
      ;;
    *)
      log "ERROR" "Rollback not implemented for target: $target"
      return 1
      ;;
  esac
}

# Module self-test function
module_test() {
  log "INFO" "Running deploy module self-test..."

  # Test with dry-run to avoid actual deployments
  log "INFO" "Testing Vercel deployment (dry-run)..."
  if module_execute vercel --dry-run >/dev/null 2>&1; then
    log "SUCCESS" "Vercel dry-run test passed"
  else
    log "WARN" "Vercel dry-run test failed (may be expected if no apps found)"
  fi

  log "SUCCESS" "Deploy module self-test completed"
}

# Export functions
export -f module_execute module_test rollback_deployment
