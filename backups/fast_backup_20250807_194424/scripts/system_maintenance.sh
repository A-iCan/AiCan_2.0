#!/bin/bash
# AiCan 2.0 System Maintenance Script
# Provides common maintenance operations

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
BASE_DIR="$(dirname "$SCRIPT_DIR")"
LOG_DIR="$BASE_DIR/logs"
DATA_DIR="$BASE_DIR/data"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    local status=$1
    local message=$2
    case $status in
        "success")
            echo -e "${GREEN}✅ $message${NC}"
            ;;
        "error")
            echo -e "${RED}❌ $message${NC}"
            ;;
        "info")
            echo -e "${YELLOW}📋 $message${NC}"
            ;;
    esac
}

# Function to check system status
check_system_status() {
    print_status "info" "Checking system status..."
    
    # Check running processes
    processes=("deploy_code_improver" "workflow_manager" "task_processor")
    for proc in "${processes[@]}"; do
        if pgrep -f "$proc" > /dev/null; then
            print_status "success" "$proc is running"
        else
            print_status "error" "$proc is not running"
        fi
    done
    
    # Check disk space
    disk_usage=$(df -h "$BASE_DIR" | awk 'NR==2 {print $5}' | sed 's/%//')
    if [ "$disk_usage" -lt 90 ]; then
        print_status "success" "Disk usage: ${disk_usage}%"
    else
        print_status "error" "Disk usage critical: ${disk_usage}%"
    fi
    
    # Check recent errors
    error_count=$(find "$LOG_DIR" -name "*.log" -mtime -1 -exec grep -c "ERROR\|CRITICAL" {} + | awk '{sum += $1} END {print sum}')
    if [ -z "$error_count" ] || [ "$error_count" -eq 0 ]; then
        print_status "success" "No recent errors found"
    else
        print_status "error" "Found $error_count errors in recent logs"
    fi
}

# Function to restart services
restart_services() {
    print_status "info" "Restarting services..."
    
    # Stop all services
    "$BASE_DIR/deployment/scripts/stop_all.sh"
    sleep 5
    
    # Start all services
    "$BASE_DIR/deployment/scripts/start_all.sh"
    
    print_status "success" "Services restarted"
}

# Function to clean up old logs
cleanup_logs() {
    print_status "info" "Cleaning up old logs..."
    
    # Archive logs older than 7 days
    find "$LOG_DIR" -name "*.log" -mtime +7 -exec gzip {} \;
    
    # Delete archives older than 30 days
    find "$LOG_DIR" -name "*.log.gz" -mtime +30 -delete
    
    # Clean up empty directories
    find "$LOG_DIR" -type d -empty -delete
    
    print_status "success" "Log cleanup completed"
}

# Function to backup critical data
backup_data() {
    print_status "info" "Backing up critical data..."
    
    BACKUP_DIR="$BASE_DIR/backups/$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$BACKUP_DIR"
    
    # Backup configuration
    cp -r "$BASE_DIR/config" "$BACKUP_DIR/"
    
    # Backup data
    cp -r "$DATA_DIR" "$BACKUP_DIR/"
    
    # Create tarball
    cd "$(dirname "$BACKUP_DIR")"
    tar -czf "$(basename "$BACKUP_DIR").tar.gz" "$(basename "$BACKUP_DIR")"
    rm -rf "$BACKUP_DIR"
    
    print_status "success" "Backup created: backups/$(basename "$BACKUP_DIR").tar.gz"
}

# Function to run health check
health_check() {
    print_status "info" "Running health check..."
    
    # Run accuracy test
    if python3 "$BASE_DIR/test_production_accuracy.py" | grep -q "PRODUCTION READY"; then
        print_status "success" "Accuracy test passed"
    else
        print_status "error" "Accuracy test failed"
    fi
    
    # Check system metrics
    if [ -f "$BASE_DIR/deployment/data/system_metrics.json" ]; then
        cpu_usage=$(python3 -c "import json; print(json.load(open('$BASE_DIR/deployment/data/system_metrics.json'))['cpu_percent'])")
        memory_usage=$(python3 -c "import json; print(json.load(open('$BASE_DIR/deployment/data/system_metrics.json'))['memory']['percent'])")
        
        print_status "info" "CPU Usage: ${cpu_usage}%"
        print_status "info" "Memory Usage: ${memory_usage}%"
    fi
}

# Function to optimize system
optimize_system() {
    print_status "info" "Optimizing system..."
    
    # Clear Python cache
    find "$BASE_DIR" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null
    
    # Clear temporary files
    find "$BASE_DIR" -name "*.pyc" -delete
    find "$BASE_DIR" -name "*.pyo" -delete
    find "$BASE_DIR" -name "*~" -delete
    
    # Optimize database files
    for db_file in "$BASE_DIR"/*.db; do
        if [ -f "$db_file" ]; then
            python3 -c "import sqlite3; conn = sqlite3.connect('$db_file'); conn.execute('VACUUM'); conn.close()"
            print_status "success" "Optimized: $(basename "$db_file")"
        fi
    done
    
    print_status "success" "System optimization completed"
}

# Function to generate report
generate_report() {
    print_status "info" "Generating system report..."
    
    REPORT_FILE="$BASE_DIR/reports/system_report_$(date +%Y%m%d_%H%M%S).txt"
    mkdir -p "$(dirname "$REPORT_FILE")"
    
    {
        echo "AiCan 2.0 System Report"
        echo "Generated: $(date)"
        echo "========================"
        echo
        echo "System Status:"
        check_system_status
        echo
        echo "Health Check:"
        health_check
        echo
        echo "Recent Activity:"
        python3 "$BASE_DIR/show_activity.py"
    } > "$REPORT_FILE"
    
    print_status "success" "Report generated: $REPORT_FILE"
}

# Main menu
show_menu() {
    echo
    echo "AiCan 2.0 System Maintenance"
    echo "============================"
    echo "1. Check system status"
    echo "2. Restart services"
    echo "3. Clean up logs"
    echo "4. Backup data"
    echo "5. Run health check"
    echo "6. Optimize system"
    echo "7. Generate report"
    echo "8. Run all maintenance"
    echo "9. Exit"
    echo
}

# Run all maintenance tasks
run_all_maintenance() {
    print_status "info" "Running all maintenance tasks..."
    check_system_status
    cleanup_logs
    backup_data
    health_check
    optimize_system
    generate_report
    print_status "success" "All maintenance tasks completed"
}

# Main loop
if [ "$1" == "--all" ]; then
    run_all_maintenance
    exit 0
fi

while true; do
    show_menu
    read -p "Select option: " choice
    
    case $choice in
        1) check_system_status ;;
        2) restart_services ;;
        3) cleanup_logs ;;
        4) backup_data ;;
        5) health_check ;;
        6) optimize_system ;;
        7) generate_report ;;
        8) run_all_maintenance ;;
        9) print_status "info" "Exiting..."; exit 0 ;;
        *) print_status "error" "Invalid option" ;;
    esac
    
    echo
    read -p "Press Enter to continue..."
done