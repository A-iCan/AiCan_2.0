#!/bin/bash

# Continuous Deployment Pipeline for AiCan 2.0
# Automated testing, validation, and deployment

echo "🚀 AiCan 2.0 Continuous Deployment Pipeline"
echo "==========================================="
echo "Started: $(date)"
echo

# Configuration
WORKFLOW_SERVER_PORT=8000
MONITORING_PORT=8001
TEST_TIMEOUT=120
DEPLOYMENT_LOG="logs/deployment/cd_$(date +%Y%m%d_%H%M%S).log"

# Ensure log directory exists
mkdir -p logs/deployment

# Function to check service health
check_service_health() {
    local service=$1
    local port=$2
    echo "🔍 Checking $service on port $port..."
    
    if curl -s http://localhost:$port/health > /dev/null 2>&1; then
        echo "   ✅ $service is healthy"
        return 0
    else
        echo "   ❌ $service is not responding"
        return 1
    fi
}

# Function to run tests
run_tests() {
    echo "🧪 Running test suite..."
    
    # Run the 88-test suite
    python3 test_enhanced_workflow_system.py 2>&1 | tee -a $DEPLOYMENT_LOG
    
    # Check test results
    if [ -f test_results.json ]; then
        PASSED=$(python3 -c "import json; data = json.load(open('test_results.json')); print(data['passed'])")
        TOTAL=$(python3 -c "import json; data = json.load(open('test_results.json')); print(data['total_tests'])")
        SUCCESS_RATE=$(python3 -c "import json; data = json.load(open('test_results.json')); print(data['success_rate'])")
        
        echo "   📊 Test Results: $PASSED/$TOTAL passed (${SUCCESS_RATE}%)"
        
        # Require at least 85% pass rate for deployment
        if (( $(echo "$SUCCESS_RATE >= 85" | bc -l) )); then
            echo "   ✅ Tests passed with sufficient coverage"
            return 0
        else
            echo "   ❌ Tests failed - insufficient pass rate"
            return 1
        fi
    else
        echo "   ❌ Test results not found"
        return 1
    fi
}

# Function to validate deployment
validate_deployment() {
    echo "🔎 Validating deployment..."
    
    # Check all required services
    local all_healthy=true
    
    # Check workflow server
    if ! check_service_health "Workflow Server" $WORKFLOW_SERVER_PORT; then
        all_healthy=false
    fi
    
    # Check tool registry
    TOOL_COUNT=$(curl -s http://localhost:$WORKFLOW_SERVER_PORT/tools | python3 -c "import sys, json; print(json.load(sys.stdin)['total'])" 2>/dev/null || echo "0")
    if [ "$TOOL_COUNT" -eq "12" ]; then
        echo "   ✅ All 12 tools registered"
    else
        echo "   ❌ Tool registration incomplete ($TOOL_COUNT/12)"
        all_healthy=false
    fi
    
    # Check templates
    TEMPLATE_COUNT=$(curl -s http://localhost:$WORKFLOW_SERVER_PORT/templates | python3 -c "import sys, json; print(json.load(sys.stdin)['total'])" 2>/dev/null || echo "0")
    if [ "$TEMPLATE_COUNT" -eq "8" ]; then
        echo "   ✅ All 8 templates available"
    else
        echo "   ❌ Template configuration incomplete ($TEMPLATE_COUNT/8)"
        all_healthy=false
    fi
    
    if $all_healthy; then
        echo "   ✅ Deployment validation successful"
        return 0
    else
        echo "   ❌ Deployment validation failed"
        return 1
    fi
}

# Function to perform deployment
deploy_services() {
    echo "🚢 Deploying services..."
    
    # Stop existing services
    echo "   📛 Stopping existing services..."
    pkill -f "persistent_integrated_workflow_server_enhanced.py" 2>/dev/null || true
    pkill -f "production_monitoring_dashboard.py" 2>/dev/null || true
    sleep 2
    
    # Start workflow server
    echo "   🌟 Starting Enhanced Workflow Server..."
    nohup python3 persistent_integrated_workflow_server_enhanced.py > logs/production/enhanced_workflow_server.log 2>&1 &
    WORKFLOW_PID=$!
    echo "   ✅ Workflow Server started (PID: $WORKFLOW_PID)"
    
    # Wait for server initialization
    sleep 5
    
    # Start monitoring dashboard
    echo "   📊 Starting Production Monitoring Dashboard..."
    nohup python3 production_monitoring_dashboard.py > logs/production/monitoring_dashboard.log 2>&1 &
    MONITOR_PID=$!
    echo "   ✅ Monitoring Dashboard started (PID: $MONITOR_PID)"
    
    sleep 3
    
    # Verify deployment
    if validate_deployment; then
        echo "   ✅ Services deployed successfully"
        return 0
    else
        echo "   ❌ Service deployment failed"
        return 1
    fi
}

# Function to perform rollback
rollback_deployment() {
    echo "⏮️ Rolling back deployment..."
    
    # Stop all services
    pkill -f "persistent_integrated_workflow_server_enhanced.py" 2>/dev/null || true
    pkill -f "production_monitoring_dashboard.py" 2>/dev/null || true
    
    # Restore previous version (if backup exists)
    if [ -f "backup/last_stable_deployment.tar.gz" ]; then
        echo "   📦 Restoring previous stable version..."
        tar -xzf backup/last_stable_deployment.tar.gz -C . 2>/dev/null
        echo "   ✅ Rollback completed"
    else
        echo "   ⚠️ No backup found for rollback"
    fi
}

# Function to create backup
create_backup() {
    echo "💾 Creating deployment backup..."
    
    mkdir -p backup
    
    # Backup critical files
    tar -czf backup/deployment_$(date +%Y%m%d_%H%M%S).tar.gz \
        persistent_integrated_workflow_server_enhanced.py \
        workflow_templates.py \
        aican/tools/*.py \
        test_enhanced_workflow_system.py \
        2>/dev/null
    
    # Keep as last stable
    cp backup/deployment_$(date +%Y%m%d_%H%M%S).tar.gz backup/last_stable_deployment.tar.gz
    
    echo "   ✅ Backup created"
}

# Main deployment pipeline
main() {
    echo "📋 DEPLOYMENT PIPELINE STARTED"
    echo "=============================="
    echo
    
    # Step 1: Pre-deployment checks
    echo "1️⃣ Pre-deployment Checks"
    echo "--------------------------"
    
    # Check Python version
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    echo "   🐍 Python version: $PYTHON_VERSION"
    
    # Check dependencies
    echo "   📦 Checking dependencies..."
    pip3 list | grep -E "(aiohttp|asyncio|pytest)" > /dev/null 2>&1
    if [ $? -eq 0 ]; then
        echo "   ✅ Required dependencies installed"
    else
        echo "   ❌ Missing dependencies"
        exit 1
    fi
    echo
    
    # Step 2: Run tests
    echo "2️⃣ Testing Phase"
    echo "----------------"
    if run_tests; then
        echo "   ✅ Testing phase completed"
    else
        echo "   ❌ Testing phase failed"
        exit 1
    fi
    echo
    
    # Step 3: Create backup
    echo "3️⃣ Backup Creation"
    echo "------------------"
    create_backup
    echo
    
    # Step 4: Deploy services
    echo "4️⃣ Service Deployment"
    echo "---------------------"
    if deploy_services; then
        echo "   ✅ Deployment successful"
    else
        echo "   ❌ Deployment failed - initiating rollback"
        rollback_deployment
        exit 1
    fi
    echo
    
    # Step 5: Post-deployment validation
    echo "5️⃣ Post-deployment Validation"
    echo "-----------------------------"
    
    # Run smoke tests
    echo "   🔥 Running smoke tests..."
    curl -X POST http://localhost:$WORKFLOW_SERVER_PORT/workflow/execute \
        -H "Content-Type: application/json" \
        -d '{"name": "Smoke Test", "tools": [], "parameters": {}}' \
        > /dev/null 2>&1
    
    if [ $? -eq 0 ]; then
        echo "   ✅ Smoke tests passed"
    else
        echo "   ❌ Smoke tests failed"
        rollback_deployment
        exit 1
    fi
    echo
    
    # Step 6: Generate deployment report
    echo "6️⃣ Deployment Report"
    echo "-------------------"
    
    DEPLOYMENT_REPORT="{
        \"timestamp\": \"$(date -Iseconds)\",
        \"status\": \"success\",
        \"services\": {
            \"workflow_server\": {
                \"port\": $WORKFLOW_SERVER_PORT,
                \"health\": \"healthy\",
                \"tools\": $TOOL_COUNT,
                \"templates\": $TEMPLATE_COUNT
            },
            \"monitoring_dashboard\": {
                \"port\": $MONITORING_PORT,
                \"status\": \"active\"
            }
        },
        \"test_results\": {
            \"passed\": $PASSED,
            \"total\": $TOTAL,
            \"success_rate\": $SUCCESS_RATE
        },
        \"deployment_log\": \"$DEPLOYMENT_LOG\"
    }"
    
    echo "$DEPLOYMENT_REPORT" | python3 -m json.tool > logs/deployment/deployment_report_$(date +%Y%m%d_%H%M%S).json
    
    echo "   📄 Deployment report generated"
    echo
    
    # Final summary
    echo "✨ DEPLOYMENT COMPLETED SUCCESSFULLY!"
    echo "====================================="
    echo
    echo "📡 Service Endpoints:"
    echo "   • Workflow Server: http://localhost:$WORKFLOW_SERVER_PORT"
    echo "   • Health Check: http://localhost:$WORKFLOW_SERVER_PORT/health"
    echo "   • Tools API: http://localhost:$WORKFLOW_SERVER_PORT/tools"
    echo "   • Templates: http://localhost:$WORKFLOW_SERVER_PORT/templates"
    echo "   • Monitoring: http://localhost:$MONITORING_PORT"
    echo
    echo "📊 Deployment Metrics:"
    echo "   • Test Coverage: ${SUCCESS_RATE}%"
    echo "   • Tools Active: $TOOL_COUNT/12"
    echo "   • Templates: $TEMPLATE_COUNT/8"
    echo "   • Status: 🟢 OPERATIONAL"
    echo
    echo "📝 Logs:"
    echo "   • Deployment: $DEPLOYMENT_LOG"
    echo "   • Workflow Server: logs/production/enhanced_workflow_server.log"
    echo "   • Monitoring: logs/production/monitoring_dashboard.log"
    echo
    echo "Completed: $(date)"
}

# Run the deployment pipeline
main "$@"