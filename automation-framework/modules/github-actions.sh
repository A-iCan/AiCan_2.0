#!/usr/bin/env bash
# GitHub Actions Integration Module - SOLID compliant
# Single Responsibility: GitHub Actions workflow generation and management
# Follows GitHub best practices and enterprise CI/CD patterns

set -euo pipefail

# Module Dependencies (Dependency Inversion Principle)
if [[ -z "${CORE_DIR:-}" ]]; then
    CORE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../core" && pwd)"
fi

source "${CORE_DIR}/logging.sh" 2>/dev/null || {
    echo "[ERROR] Failed to load logging dependency" >&2
    return 1
}

source "${CORE_DIR}/validation.sh" 2>/dev/null || {
    echo "[ERROR] Failed to load validation dependency" >&2
    return 1
}

# GitHub Actions Constants
declare -r WORKFLOWS_DIR=".github/workflows"
declare -r DEFAULT_WORKFLOW_NAME="aican-automation.yml"
declare -r GITHUB_API_URL="https://api.github.com"

# Module State
declare -A WORKFLOW_TEMPLATES=()
declare -g GITHUB_ACTIONS_INITIALIZED=false
declare -g GITHUB_TOKEN=""

# GitHub Actions Interface (Interface Segregation Principle)
init_github_actions() {
    log_info "Initializing GitHub Actions integration module"
    
    # Load GitHub token from environment or config
    GITHUB_TOKEN="${GITHUB_TOKEN:-$(get_config "github.token" "")}"
    
    # Create workflows directory if it doesn't exist
    if [[ ! -d "$WORKFLOWS_DIR" ]]; then
        mkdir -p "$WORKFLOWS_DIR" || {
            log_error "Failed to create workflows directory: $WORKFLOWS_DIR"
            return 1
        }
        log_debug "Created workflows directory: $WORKFLOWS_DIR"
    fi
    
    # Load workflow templates
    load_workflow_templates || {
        log_warning "Failed to load workflow templates - some features may be limited"
    }
    
    # Validate GitHub CLI availability if token is provided
    if [[ -n "$GITHUB_TOKEN" ]] && ! command -v gh &> /dev/null; then
        log_warning "GitHub CLI not found - some features will be limited"
    fi
    
    GITHUB_ACTIONS_INITIALIZED=true
    log_info "GitHub Actions integration initialized successfully"
    
    return 0
}

# Workflow Template Management (Single Responsibility)
load_workflow_templates() {
    log_debug "Loading GitHub Actions workflow templates"
    
    # Basic CI/CD Template
    WORKFLOW_TEMPLATES["basic-ci"]=$(cat << 'EOF'
name: AiCan Automation CI
on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: macos-latest
    strategy:
      matrix:
        os: [macos-12, macos-13, macos-14]
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Setup Homebrew
      uses: Homebrew/actions/setup-homebrew@master
    
    - name: Install dependencies
      run: |
        brew install yq jq
    
    - name: Run validation
      run: |
        ./bin/aican build --validate
    
    - name: Run tests
      run: |
        ./bin/aican test --coverage
    
    - name: Upload test results
      uses: actions/upload-artifact@v3
      if: always()
      with:
        name: test-results-${{ matrix.os }}
        path: test-results/
EOF
    )
    
    # Advanced CI/CD with Security Scanning
    WORKFLOW_TEMPLATES["advanced-ci"]=$(cat << 'EOF'
name: AiCan Automation Advanced CI
on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]
  schedule:
    - cron: '0 2 * * 0'  # Weekly security scan

env:
  HOMEBREW_NO_INSTALL_CLEANUP: 1
  HOMEBREW_NO_AUTO_UPDATE: 1

jobs:
  security-scan:
    runs-on: macos-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: Run security scan
      run: |
        brew install shellcheck
        find . -name "*.sh" -exec shellcheck {} \;
    
    - name: Scan for secrets
      uses: trufflesecurity/trufflehog@main
      with:
        path: ./
        base: main
        head: HEAD

  test:
    runs-on: macos-latest
    needs: security-scan
    strategy:
      fail-fast: false
      matrix:
        os: [macos-12, macos-13, macos-14]
        xcode: ['14.2', '15.0']
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Setup Xcode
      uses: maxim-lobanov/setup-xcode@v1
      with:
        xcode-version: ${{ matrix.xcode }}
    
    - name: Cache Homebrew
      uses: actions/cache@v3
      with:
        path: |
          ~/Library/Caches/Homebrew
          /opt/homebrew/var/homebrew/locks
        key: ${{ runner.os }}-homebrew-${{ hashFiles('**/Brewfile') }}
        restore-keys: |
          ${{ runner.os }}-homebrew-
    
    - name: Install dependencies
      run: |
        ./bin/aican homebrew install yq jq shellcheck
    
    - name: Validate configuration
      run: |
        ./bin/aican config validate
    
    - name: Build automation
      run: |
        ./bin/aican build --optimize --parallel
    
    - name: Run comprehensive tests
      run: |
        ./bin/aican test --coverage --integration
    
    - name: Generate reports
      run: |
        ./bin/aican report generate --format=junit
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage/coverage.xml
        flags: unittests
        name: codecov-${{ matrix.os }}-${{ matrix.xcode }}

  deploy:
    runs-on: macos-latest
    needs: test
    if: github.ref == 'refs/heads/main'
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Deploy automation
      run: |
        ./bin/aican deploy --target=production
      env:
        DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
EOF
    )
    
    # Enterprise Template with Compliance
    WORKFLOW_TEMPLATES["enterprise-ci"]=$(cat << 'EOF'
name: AiCan Enterprise Automation
on:
  push:
    branches: [ main, develop, release/* ]
  pull_request:
    branches: [ main, develop ]
  schedule:
    - cron: '0 1 * * 1-5'  # Daily security scan on weekdays

env:
  HOMEBREW_NO_INSTALL_CLEANUP: 1
  HOMEBREW_NO_AUTO_UPDATE: 1
  NODE_ENV: production

jobs:
  compliance-check:
    runs-on: macos-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: SOC 2 Compliance Check
      run: |
        ./bin/aican security audit --compliance=soc2
    
    - name: License Compliance
      run: |
        brew install licensefinder
        license_finder --decisions-file=.license-decisions.yml

  security-scan:
    runs-on: macos-latest
    needs: compliance-check
    steps:
    - uses: actions/checkout@v4
    
    - name: Static Analysis
      run: |
        brew install shellcheck hadolint
        find . -name "*.sh" -exec shellcheck -S error {} \;
        find . -name "Dockerfile*" -exec hadolint {} \;
    
    - name: Dependency Scan
      run: |
        brew install osv-scanner
        osv-scanner --format=json .
    
    - name: Secret Scanning
      uses: trufflesecurity/trufflehog@main
      with:
        path: ./
        base: main
        head: HEAD
        extra_args: --debug --only-verified

  test-matrix:
    runs-on: macos-latest
    needs: security-scan
    strategy:
      fail-fast: false
      matrix:
        os: [macos-12, macos-13, macos-14]
        xcode: ['14.2', '15.0', '15.1']
        configuration: [debug, release]
    
    steps:
    - uses: actions/checkout@v4
      with:
        fetch-depth: 0  # Full history for SonarQube
    
    - name: Setup Environment
      run: |
        echo "MATRIX_OS=${{ matrix.os }}" >> $GITHUB_ENV
        echo "MATRIX_XCODE=${{ matrix.xcode }}" >> $GITHUB_ENV
        echo "MATRIX_CONFIG=${{ matrix.configuration }}" >> $GITHUB_ENV
    
    - name: Cache Dependencies
      uses: actions/cache@v3
      with:
        path: |
          ~/Library/Caches/Homebrew
          ~/.cache/aican-automation
        key: deps-${{ matrix.os }}-${{ matrix.xcode }}-${{ hashFiles('**/dependencies.lock') }}
    
    - name: Install Enterprise Tools
      run: |
        ./bin/aican homebrew install yq jq shellcheck sonar-scanner
        ./bin/aican module install enterprise-security
    
    - name: Build with Configuration
      run: |
        ./bin/aican build \
          --configuration=${{ matrix.configuration }} \
          --optimize \
          --parallel \
          --enterprise
    
    - name: Run Test Suite
      run: |
        ./bin/aican test \
          --suite=unit,integration,e2e \
          --coverage \
          --compliance \
          --output=junit,coverage,sonar
    
    - name: SonarQube Analysis
      run: |
        sonar-scanner \
          -Dsonar.projectKey=aican-automation \
          -Dsonar.host.url=${{ secrets.SONAR_HOST_URL }} \
          -Dsonar.login=${{ secrets.SONAR_TOKEN }}
    
    - name: Upload Artifacts
      uses: actions/upload-artifact@v3
      if: always()
      with:
        name: test-results-${{ matrix.os }}-${{ matrix.xcode }}-${{ matrix.configuration }}
        path: |
          test-results/
          coverage/
          compliance/

  performance-test:
    runs-on: macos-latest
    needs: test-matrix
    steps:
    - uses: actions/checkout@v4
    
    - name: Performance Benchmarks
      run: |
        ./bin/aican test performance --benchmark --profile
    
    - name: Performance Regression Analysis
      run: |
        ./bin/aican analyze performance --baseline=main --threshold=10%

  deploy-staging:
    runs-on: macos-latest
    needs: [test-matrix, performance-test]
    if: github.ref == 'refs/heads/develop'
    environment: staging
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Deploy to Staging
      run: |
        ./bin/aican deploy staging --validate --smoke-test
      env:
        STAGING_TOKEN: ${{ secrets.STAGING_TOKEN }}
    
    - name: Integration Tests (Staging)
      run: |
        ./bin/aican test integration --target=staging --timeout=30m

  deploy-production:
    runs-on: macos-latest
    needs: [test-matrix, performance-test]
    if: github.ref == 'refs/heads/main'
    environment: production
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Production Deployment
      run: |
        ./bin/aican deploy production \
          --blue-green \
          --health-check \
          --rollback-on-failure
      env:
        PRODUCTION_TOKEN: ${{ secrets.PRODUCTION_TOKEN }}
    
    - name: Post-Deploy Verification
      run: |
        ./bin/aican verify production --comprehensive
EOF
    )
    
    log_debug "Loaded ${#WORKFLOW_TEMPLATES[@]} workflow templates"
    return 0
}

# Workflow Generation (Single Responsibility)
generate_workflow() {
    local template_name="$1"
    local output_file="${2:-$DEFAULT_WORKFLOW_NAME}"
    local custom_config="${3:-}"
    
    # Validation
    validate_string "$template_name" 50 "^[a-zA-Z0-9_-]+$" "template_name" || {
        log_error "Invalid template name: $template_name"
        return 1
    }
    
    validate_file_path "$output_file" false "yml yaml" || {
        log_error "Invalid output file: $output_file"
        return 1
    }
    
    ensure_github_actions_ready || return 1
    
    # Check if template exists
    if [[ -z "${WORKFLOW_TEMPLATES[$template_name]:-}" ]]; then
        log_error "Unknown workflow template: $template_name"
        log_info "Available templates: ${!WORKFLOW_TEMPLATES[*]}"
        return 1
    fi
    
    local workflow_content="${WORKFLOW_TEMPLATES[$template_name]}"
    local output_path="${WORKFLOWS_DIR}/${output_file}"
    
    # Apply custom configuration if provided
    if [[ -n "$custom_config" ]] && [[ -f "$custom_config" ]]; then
        log_debug "Applying custom configuration from: $custom_config"
        workflow_content=$(apply_custom_config "$workflow_content" "$custom_config")
    fi
    
    # Write workflow file
    log_info "Generating workflow: $template_name -> $output_path"
    
    echo "$workflow_content" > "$output_path" || {
        log_error "Failed to write workflow file: $output_path"
        return 1
    }
    
    # Validate generated YAML
    if command -v yq &> /dev/null; then
        if yq eval '.' "$output_path" > /dev/null 2>&1; then
            log_info "Workflow YAML validation passed"
        else
            log_error "Generated workflow has invalid YAML syntax"
            return 1
        fi
    else
        log_warning "yq not available - skipping YAML validation"
    fi
    
    log_info "Workflow generated successfully: $output_path"
    return 0
}

# Custom configuration application
apply_custom_config() {
    local workflow_content="$1"
    local config_file="$2"
    
    # Load custom configuration
    if [[ ! -f "$config_file" ]]; then
        log_error "Custom config file not found: $config_file"
        return 1
    fi
    
    # Simple variable substitution for now
    # In a more advanced implementation, this would use yq for complex YAML manipulation
    local custom_vars
    if custom_vars=$(yq eval '.variables // {}' "$config_file" 2>/dev/null); then
        while IFS='=' read -r key value; do
            if [[ -n "$key" ]] && [[ -n "$value" ]]; then
                workflow_content="${workflow_content//\{\{$key\}\}/$value}"
            fi
        done < <(echo "$custom_vars" | yq eval 'to_entries | .[] | .key + "=" + .value' -)
    fi
    
    echo "$workflow_content"
}

# Workflow validation and linting
validate_workflow() {
    local workflow_file="$1"
    local strict_mode="${2:-false}"
    
    validate_file_path "$workflow_file" true "yml yaml" || {
        log_error "Invalid workflow file: $workflow_file"
        return 1
    }
    
    log_info "Validating GitHub Actions workflow: $workflow_file"
    
    local validation_errors=0
    
    # YAML syntax validation
    if command -v yq &> /dev/null; then
        if ! yq eval '.' "$workflow_file" > /dev/null 2>&1; then
            log_error "Workflow has invalid YAML syntax"
            ((validation_errors++))
        fi
    fi
    
    # GitHub Actions schema validation
    if command -v gh &> /dev/null && [[ -n "$GITHUB_TOKEN" ]]; then
        log_debug "Running GitHub Actions schema validation"
        
        if gh workflow view --ref HEAD "$workflow_file" --yaml > /dev/null 2>&1; then
            log_debug "GitHub Actions schema validation passed"
        else
            log_warning "GitHub Actions schema validation failed"
            if [[ "$strict_mode" == "true" ]]; then
                ((validation_errors++))
            fi
        fi
    fi
    
    # Best practices validation
    local workflow_content
    workflow_content=$(cat "$workflow_file")
    
    # Check for security best practices
    if echo "$workflow_content" | grep -q "actions/checkout@v[1-2]"; then
        log_warning "Using outdated checkout action - recommend v4+"
        if [[ "$strict_mode" == "true" ]]; then
            ((validation_errors++))
        fi
    fi
    
    if echo "$workflow_content" | grep -q "\${{ github.event.pull_request.head.repo.full_name }}"; then
        log_warning "Potential security risk - using untrusted PR data"
        if [[ "$strict_mode" == "true" ]]; then
            ((validation_errors++))
        fi
    fi
    
    # Check for performance optimizations
    if ! echo "$workflow_content" | grep -q "actions/cache"; then
        log_info "Consider adding caching for better performance"
    fi
    
    if [[ $validation_errors -eq 0 ]]; then
        log_info "Workflow validation passed"
        return 0
    else
        log_error "Workflow validation failed with $validation_errors errors"
        return 1
    fi
}

# GitHub repository integration
setup_github_repository() {
    local repo_name="$1"
    local visibility="${2:-private}"
    local initialize_workflows="${3:-true}"
    
    validate_string "$repo_name" 100 "^[a-zA-Z0-9._-]+$" "repo_name" || {
        log_error "Invalid repository name: $repo_name"
        return 1
    }
    
    if ! command -v gh &> /dev/null; then
        log_error "GitHub CLI not available - cannot setup repository"
        return 1
    fi
    
    log_info "Setting up GitHub repository: $repo_name"
    
    # Create repository if it doesn't exist
    if ! gh repo view "$repo_name" > /dev/null 2>&1; then
        log_info "Creating GitHub repository: $repo_name"
        
        if gh repo create "$repo_name" --"$visibility" --clone; then
            log_info "Repository created successfully"
        else
            log_error "Failed to create repository"
            return 1
        fi
    else
        log_info "Repository already exists: $repo_name"
    fi
    
    # Initialize basic workflows if requested
    if [[ "$initialize_workflows" == "true" ]]; then
        log_info "Initializing basic CI/CD workflows"
        
        generate_workflow "basic-ci" "ci.yml" || {
            log_warning "Failed to generate basic CI workflow"
        }
        
        # Commit workflows if in git repository
        if git rev-parse --git-dir > /dev/null 2>&1; then
            git add "$WORKFLOWS_DIR" || true
            git commit -m "Add AiCan automation workflows" || true
            git push origin main || true
        fi
    fi
    
    return 0
}

# Workflow status and monitoring
get_workflow_status() {
    local repo="${1:-}"
    local workflow_name="${2:-}"
    local format="${3:-text}"
    
    if ! command -v gh &> /dev/null; then
        log_error "GitHub CLI not available"
        return 1
    fi
    
    if [[ -z "$GITHUB_TOKEN" ]]; then
        log_error "GitHub token not configured"
        return 1
    fi
    
    log_debug "Retrieving workflow status for: ${repo:-current repo}"
    
    local status_data
    if [[ -n "$workflow_name" ]]; then
        status_data=$(gh run list --workflow="$workflow_name" --json status,conclusion,createdAt,headBranch 2>/dev/null || echo "[]")
    else
        status_data=$(gh run list --json status,conclusion,createdAt,headBranch,workflowName 2>/dev/null || echo "[]")
    fi
    
    case "$format" in
        "json")
            echo "$status_data"
            ;;
        "yaml")
            echo "$status_data" | yq eval -P '.'
            ;;
        *)
            # Text format
            if [[ "$status_data" != "[]" ]]; then
                echo "GitHub Actions Workflow Status:"
                echo "==============================="
                echo "$status_data" | jq -r '.[] | "• \(.workflowName // "Unknown"): \(.status) (\(.conclusion // "running")) - \(.headBranch) - \(.createdAt)"'
            else
                echo "No workflow runs found"
            fi
            ;;
    esac
}

# Utility functions
ensure_github_actions_ready() {
    if [[ "$GITHUB_ACTIONS_INITIALIZED" != "true" ]]; then
        log_warning "GitHub Actions module not initialized - initializing now"
        init_github_actions || {
            log_error "Failed to initialize GitHub Actions module"
            return 1
        }
    fi
    
    return 0
}

list_workflow_templates() {
    echo "Available workflow templates:"
    echo "============================"
    
    for template in "${!WORKFLOW_TEMPLATES[@]}"; do
        echo "• $template"
    done
}

get_github_actions_status() {
    local status_json
    
    status_json=$(cat << EOF
{
  "module": "github-actions",
  "initialized": $GITHUB_ACTIONS_INITIALIZED,
  "github_cli_available": $(command -v gh &> /dev/null && echo "true" || echo "false"),
  "token_configured": $([ -n "$GITHUB_TOKEN" ] && echo "true" || echo "false"),
  "workflows_directory": "$WORKFLOWS_DIR",
  "templates_loaded": ${#WORKFLOW_TEMPLATES[@]},
  "template_names": [$(printf '"%s",' "${!WORKFLOW_TEMPLATES[@]}" | sed 's/,$//')],
  "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%S.%3NZ)"
}
EOF
    )
    
    echo "$status_json"
}

# Module command interface
module_github_actions() {
    local subcommand="$1"
    shift
    
    case "$subcommand" in
        "generate")
            generate_workflow "$@"
            ;;
        "validate")
            validate_workflow "$@"
            ;;
        "setup-repo")
            setup_github_repository "$@"
            ;;
        "status")
            get_workflow_status "$@"
            ;;
        "templates")
            list_workflow_templates
            ;;
        "module-status")
            get_github_actions_status
            ;;
        *)
            log_error "Unknown github-actions subcommand: $subcommand"
            echo "Available commands: generate, validate, setup-repo, status, templates, module-status"
            return 1
            ;;
    esac
}

# Cleanup function
cleanup_github_actions() {
    log_debug "Cleaning up GitHub Actions module"
    WORKFLOW_TEMPLATES=()
    GITHUB_ACTIONS_INITIALIZED=false
    GITHUB_TOKEN=""
}

# Module self-test
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    echo "🚀 GitHub Actions Integration Module Test"
    echo "========================================"
    
    # Initialize logging for testing
    if [[ -f "${CORE_DIR}/logging.sh" ]]; then
        init_logging
    fi
    
    # Test module initialization
    if init_github_actions; then
        echo "✅ Module initialization successful"
    else
        echo "❌ Module initialization failed"
        exit 1
    fi
    
    # Test template listing
    echo ""
    echo "Available templates:"
    list_workflow_templates
    
    # Test workflow generation (dry run)
    echo ""
    echo "Testing workflow generation..."
    mkdir -p "test-workflows"
    if generate_workflow "basic-ci" "test-ci.yml"; then
        echo "✅ Workflow generation successful"
        if [[ -f "$WORKFLOWS_DIR/test-ci.yml" ]]; then
            echo "✅ Workflow file created"
        fi
    else
        echo "❌ Workflow generation failed"
    fi
    
    echo ""
    echo "Module Status:"
    get_github_actions_status | jq '.'
    
    echo ""
    echo "🚀 GitHub Actions module test completed"
fi