#!/bin/bash
# ============================================================================
# AiCan Fly - Deployment Validation Script
# Validates deployment success and API functionality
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
DEPLOYMENT_URL="${1:-}"
TIMEOUT=30

if [ -z "$DEPLOYMENT_URL" ]; then
    error "Usage: $0 <deployment_url>"
    exit 1
fi

info "🔍 Validating deployment at: $DEPLOYMENT_URL"

# Function to test HTTP endpoint
test_endpoint() {
    local url=$1
    local expected_status=${2:-200}
    local description=$3
    
    info "Testing $description: $url"
    
    local response=$(curl -s -w "%{http_code}|%{time_total}" --connect-timeout $TIMEOUT "$url" || echo "000|999")
    local http_code=$(echo $response | cut -d'|' -f1)
    local time_total=$(echo $response | cut -d'|' -f2)
    
    if [ "$http_code" = "$expected_status" ]; then
        success "✅ $description (HTTP $http_code) - ${time_total}s"
        return 0
    else
        error "❌ $description (HTTP $http_code) - Expected $expected_status"
        return 1
    fi
}

# Function to test API endpoints
test_api_endpoints() {
    local base_url=$1
    local failed_tests=0
    
    info "🧪 Testing API endpoints..."
    
    # Test health endpoint
    if test_endpoint "${base_url}/api/health" 200 "Health Check"; then
        # Get health data
        local health_data=$(curl -s "${base_url}/api/health" 2>/dev/null || echo "{}")
        local status=$(echo "$health_data" | grep -o '"status":"[^"]*"' | cut -d'"' -f4 || echo "unknown")
        local duffel_configured=$(echo "$health_data" | grep -o '"configured":[^,]*' | cut -d':' -f2 || echo "false")
        
        info "  Status: $status"
        info "  Duffel configured: $duffel_configured"
    else
        ((failed_tests++))
    fi
    
    # Test search endpoint (may return 404 without query params)
    if test_endpoint "${base_url}/api/search" 404 "Search API (without params)" || test_endpoint "${base_url}/api/search" 200 "Search API (without params)"; then
        success "Search API is responsive"
    else
        warn "Search API not responding as expected"
        ((failed_tests++))
    fi
    
    # Test homepage
    if test_endpoint "$base_url" 200 "Homepage"; then
        success "Homepage is accessible"
    else
        error "Homepage is not accessible"
        ((failed_tests++))
    fi
    
    return $failed_tests
}

# Function to test Duffel integration
test_duffel_integration() {
    local base_url=$1
    
    info "✈️  Testing Duffel integration..."
    
    # Try a search with minimal parameters
    local search_url="${base_url}/api/search?origin=SGN&destination=PDX&departure=2024-12-01"
    
    info "Testing flight search: $search_url"
    
    local response=$(curl -s -w "%{http_code}" --connect-timeout $TIMEOUT "$search_url" || echo "000")
    local http_code=$(echo $response | tail -c 4)
    
    case $http_code in
        200)
            success "✅ Duffel search API is working"
            return 0
            ;;
        400|422)
            warn "⚠️  Duffel API responded with $http_code (may need valid parameters)"
            return 0
            ;;
        500)
            warn "⚠️  Duffel API error (HTTP 500) - check server logs"
            return 1
            ;;
        *)
            warn "⚠️  Duffel API returned HTTP $http_code"
            return 1
            ;;
    esac
}

# Function to validate SSL and security
test_security() {
    local base_url=$1
    
    info "🔒 Testing security configuration..."
    
    # Test HTTPS redirect (if applicable)
    if [[ $base_url == https://* ]]; then
        success "✅ Using HTTPS"
        
        # Test security headers
        local headers=$(curl -s -I "$base_url" 2>/dev/null || echo "")
        
        if echo "$headers" | grep -qi "x-frame-options"; then
            success "✅ X-Frame-Options header present"
        else
            warn "⚠️  X-Frame-Options header missing"
        fi
        
        if echo "$headers" | grep -qi "x-content-type-options"; then
            success "✅ X-Content-Type-Options header present"
        else
            warn "⚠️  X-Content-Type-Options header missing"
        fi
    else
        warn "⚠️  Not using HTTPS"
    fi
}

# Function to generate report
generate_report() {
    local total_tests=$1
    local failed_tests=$2
    local success_rate=$(( (total_tests - failed_tests) * 100 / total_tests ))
    
    info "📊 Validation Report"
    echo "================================"
    echo "Total tests: $total_tests"
    echo "Passed: $((total_tests - failed_tests))"
    echo "Failed: $failed_tests"
    echo "Success rate: ${success_rate}%"
    echo "================================"
    
    if [ $failed_tests -eq 0 ]; then
        success "🎉 All validation tests passed!"
        return 0
    else
        error "❌ $failed_tests test(s) failed"
        return 1
    fi
}

# Main validation function
main() {
    local total_tests=0
    local failed_tests=0
    
    info "🚀 Starting AiCan Fly deployment validation..."
    
    # Test API endpoints
    test_api_endpoints "$DEPLOYMENT_URL"
    local api_failures=$?
    failed_tests=$((failed_tests + api_failures))
    total_tests=$((total_tests + 3))  # health, search, homepage
    
    # Test Duffel integration
    test_duffel_integration "$DEPLOYMENT_URL"
    if [ $? -ne 0 ]; then
        ((failed_tests++))
    fi
    ((total_tests++))
    
    # Test security
    test_security "$DEPLOYMENT_URL"
    # Security tests are informational, don't count as failures
    
    # Generate final report
    generate_report $total_tests $failed_tests
    return $?
}

# Execute main function
main "$@"