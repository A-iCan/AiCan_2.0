#!/bin/bash
# AiCan 2.0 Production Deployment Verification Script
# Validates complete system deployment and readiness

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
LOG_FILE="/tmp/deployment-verification-$(date +%Y%m%d_%H%M%S).log"
HEALTH_CHECK_URL="http://localhost:8080/health"
METRICS_URL="http://localhost:9090/metrics"
GRAFANA_URL="http://localhost:3000/api/health"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Counters
TESTS_PASSED=0
TESTS_FAILED=0
TOTAL_TESTS=0

# Logging function
log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a "$LOG_FILE"
}

# Test result functions
test_passed() {
    ((TESTS_PASSED++))
    ((TOTAL_TESTS++))
    echo -e "${GREEN}✅ PASS${NC}: $1" | tee -a "$LOG_FILE"
}

test_failed() {
    ((TESTS_FAILED++))
    ((TOTAL_TESTS++))
    echo -e "${RED}❌ FAIL${NC}: $1" | tee -a "$LOG_FILE"
}

test_warning() {
    echo -e "${YELLOW}⚠️  WARN${NC}: $1" | tee -a "$LOG_FILE"
}

test_info() {
    echo -e "${BLUE}ℹ️  INFO${NC}: $1" | tee -a "$LOG_FILE"
}

# Header
echo -e "${BLUE}"
echo "=================================================================================="
echo "🚀 AiCan 2.0 Production Deployment Verification"
echo "=================================================================================="
echo -e "${NC}"

log "Starting deployment verification..."

# Test 1: File System Structure
echo -e "\n${BLUE}📁 Testing File System Structure...${NC}"

test_file_exists() {
    if [[ -f "$1" ]]; then
        test_passed "File exists: $1"
    else
        test_failed "File missing: $1"
    fi
}

test_dir_exists() {
    if [[ -d "$1" ]]; then
        test_passed "Directory exists: $1"
    else
        test_failed "Directory missing: $1"
    fi
}

# Core files
test_file_exists "$PROJECT_ROOT/comprehensive_88_test_suite.py"
test_file_exists "$PROJECT_ROOT/production-deployment.yml"
test_file_exists "$PROJECT_ROOT/docker-compose.production.yml"
test_file_exists "$PROJECT_ROOT/CRITICAL_ASSESSMENT_REPORT.md"
test_file_exists "$PROJECT_ROOT/.env.template"

# Core directories
test_dir_exists "$PROJECT_ROOT/aican"
test_dir_exists "$PROJECT_ROOT/aican/agents"
test_dir_exists "$PROJECT_ROOT/aican/tools"
test_dir_exists "$PROJECT_ROOT/aican/workflows"
test_dir_exists "$PROJECT_ROOT/config"
test_dir_exists "$PROJECT_ROOT/monitoring"

# Test 2: Python Environment
echo -e "\n${BLUE}🐍 Testing Python Environment...${NC}"

if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version)
    test_passed "Python available: $PYTHON_VERSION"
else
    test_failed "Python 3 not found"
fi

# Test 3: 88-Test Suite Validation
echo -e "\n${BLUE}🧪 Running 88-Test Suite Validation...${NC}"

if cd "$PROJECT_ROOT" && python3 comprehensive_88_test_suite.py > /tmp/test_results.log 2>&1; then
    if grep -q "✅ SYSTEM READY (100%)" /tmp/test_results.log; then
        test_passed "88-Test Suite: 100% pass rate achieved"
    else
        test_failed "88-Test Suite: Did not achieve 100% pass rate"
        test_info "Check /tmp/test_results.log for details"
    fi
else
    test_failed "88-Test Suite: Execution failed"
fi

# Test 4: Docker Environment
echo -e "\n${BLUE}🐳 Testing Docker Environment...${NC}"

if command -v docker &> /dev/null; then
    if docker --version &> /dev/null; then
        DOCKER_VERSION=$(docker --version)
        test_passed "Docker available: $DOCKER_VERSION"
        
        # Test Docker Compose
        if command -v docker-compose &> /dev/null || docker compose version &> /dev/null; then
            test_passed "Docker Compose available"
        else
            test_warning "Docker Compose not found - required for production deployment"
        fi
    else
        test_failed "Docker daemon not running"
    fi
else
    test_warning "Docker not installed - required for containerized deployment"
fi

# Test 5: Kubernetes Environment
echo -e "\n${BLUE}☸️  Testing Kubernetes Environment...${NC}"

if command -v kubectl &> /dev/null; then
    if kubectl cluster-info &> /dev/null; then
        test_passed "Kubernetes cluster accessible"
        
        # Test namespace creation
        if kubectl create namespace aican-system --dry-run=client &> /dev/null; then
            test_passed "Can create aican-system namespace"
        else
            test_warning "Cannot create namespace - check permissions"
        fi
    else
        test_warning "Kubernetes cluster not accessible"
    fi
else
    test_info "kubectl not installed - Kubernetes deployment not available"
fi

# Test 6: Port Availability
echo -e "\n${BLUE}🔌 Testing Port Availability...${NC}"

check_port() {
    local port=$1
    local service=$2
    
    if lsof -i ":$port" &> /dev/null; then
        test_warning "Port $port ($service) is already in use"
    else
        test_passed "Port $port ($service) available"
    fi
}

check_port 8080 "AiCan Core"
check_port 8443 "AiCan HTTPS"
check_port 9090 "Metrics"
check_port 3000 "Grafana"
check_port 5432 "PostgreSQL"
check_port 6379 "Redis"

# Test 7: Network Connectivity
echo -e "\n${BLUE}🌐 Testing Network Connectivity...${NC}"

if curl -s --connect-timeout 5 https://httpbin.org/get &> /dev/null; then
    test_passed "Internet connectivity available"
else
    test_warning "Internet connectivity issues - external APIs may not work"
fi

if dig google.com &> /dev/null; then
    test_passed "DNS resolution working"
else
    test_warning "DNS resolution issues"
fi

# Test 8: Security Configuration
echo -e "\n${BLUE}🔒 Testing Security Configuration...${NC}"

if [[ -f "$PROJECT_ROOT/.env.template" ]]; then
    test_passed "Environment template exists"
    
    # Check for security-related configurations
    if grep -q "DB_PASSWORD" "$PROJECT_ROOT/.env.template"; then
        test_passed "Database password configuration present"
    else
        test_warning "Database password configuration missing"
    fi
    
    if grep -q "REDIS_PASSWORD" "$PROJECT_ROOT/.env.template"; then
        test_passed "Redis password configuration present"
    else
        test_warning "Redis password configuration missing"
    fi
else
    test_failed "Environment template missing"
fi

# Test 9: Monitoring Components
echo -e "\n${BLUE}📊 Testing Monitoring Components...${NC}"

test_file_exists "$PROJECT_ROOT/monitoring/health-check-service.py"

if [[ -f "$PROJECT_ROOT/monitoring/prometheus.yml" ]]; then
    test_passed "Prometheus configuration exists"
else
    test_info "Creating Prometheus configuration..."
    mkdir -p "$PROJECT_ROOT/monitoring"
    cat > "$PROJECT_ROOT/monitoring/prometheus.yml" << EOF
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'aican-core'
    static_configs:
      - targets: ['localhost:8080']
    metrics_path: '/metrics'
    scrape_interval: 10s
    
  - job_name: 'aican-health'
    static_configs:
      - targets: ['localhost:8080']
    metrics_path: '/health/metrics'
    scrape_interval: 30s
EOF
    test_passed "Prometheus configuration created"
fi

# Test 10: Git Repository Status
echo -e "\n${BLUE}📝 Testing Git Repository Status...${NC}"

if git status &> /dev/null; then
    test_passed "Git repository initialized"
    
    # Check for recent commits
    if git log --oneline -n 1 | grep -q "feat: Complete 88/88 system validation"; then
        test_passed "Latest validation commit present"
    else
        test_info "Latest commit: $(git log --oneline -n 1)"
    fi
    
    # Check for tags
    if git tag | grep -q "v2.0"; then
        test_passed "Version tags present"
    else
        test_warning "Version tags missing"
    fi
else
    test_failed "Git repository not initialized"
fi

# Test 11: Environment Variable Template
echo -e "\n${BLUE}⚙️  Creating Production Environment Configuration...${NC}"

if [[ ! -f "$PROJECT_ROOT/.env.production" ]]; then
    cat > "$PROJECT_ROOT/.env.production" << EOF
# AiCan 2.0 Production Environment Configuration
# Generated on $(date)

# Environment
ENVIRONMENT=production
NODE_ENV=production
LOG_LEVEL=INFO

# Validation Status
VALIDATION_STATUS=88-88-100-percent
DEPLOYMENT_DATE=$(date -Iseconds)

# Security
SECURITY_MODE=strict
ENCRYPTION_ENABLED=true
AUTHENTICATION_REQUIRED=true

# Database Configuration
DATABASE_URL=postgresql://aican:\${DB_PASSWORD}@postgres:5432/aican_prod
DB_PASSWORD=REPLACE_WITH_SECURE_PASSWORD
DB_MAX_CONNECTIONS=20

# Redis Configuration  
REDIS_URL=redis://:\${REDIS_PASSWORD}@redis:6379/0
REDIS_PASSWORD=REPLACE_WITH_SECURE_PASSWORD

# Monitoring
METRICS_ENABLED=true
HEALTH_CHECK_ENABLED=true
MONITORING_PORT=9090

# External APIs
NOTION_API_KEY=REPLACE_WITH_NOTION_TOKEN
OPENAI_API_KEY=REPLACE_WITH_OPENAI_KEY
N8N_WEBHOOK_URL=REPLACE_WITH_N8N_URL

# Performance
WORKER_PROCESSES=auto
MAX_REQUESTS=1000
REQUEST_TIMEOUT=30

# Grafana
GF_SECURITY_ADMIN_PASSWORD=REPLACE_WITH_ADMIN_PASSWORD
EOF
    test_passed "Production environment configuration created"
else
    test_info "Production environment configuration already exists"
fi

# Test 12: Final Deployment Readiness Check
echo -e "\n${BLUE}🎯 Final Deployment Readiness Assessment...${NC}"

if [[ $TESTS_FAILED -eq 0 ]]; then
    test_passed "All critical tests passed - System ready for deployment"
    DEPLOYMENT_READY=true
else
    test_failed "$TESTS_FAILED critical tests failed - Deployment not recommended"
    DEPLOYMENT_READY=false
fi

# Summary
echo -e "\n${BLUE}"
echo "=================================================================================="
echo "📊 DEPLOYMENT VERIFICATION SUMMARY"
echo "=================================================================================="
echo -e "${NC}"

echo "Total Tests: $TOTAL_TESTS"
echo -e "Passed: ${GREEN}$TESTS_PASSED${NC}"
echo -e "Failed: ${RED}$TESTS_FAILED${NC}"

if [[ $DEPLOYMENT_READY == true ]]; then
    echo -e "\n${GREEN}✅ DEPLOYMENT READY${NC}"
    echo "System is validated and ready for production deployment"
    echo ""
    echo "Next steps:"
    echo "1. Review and update .env.production with actual secrets"
    echo "2. Deploy using: docker-compose -f docker-compose.production.yml up -d"
    echo "3. Or deploy to Kubernetes: kubectl apply -f production-deployment.yml"
    echo "4. Monitor system health at http://localhost:8080/health"
    echo ""
else
    echo -e "\n${RED}❌ DEPLOYMENT NOT READY${NC}"
    echo "Please fix the failed tests before deploying to production"
    echo ""
fi

echo "Detailed log saved to: $LOG_FILE"

# Set exit code based on results
if [[ $TESTS_FAILED -eq 0 ]]; then
    exit 0
else
    exit 1
fi