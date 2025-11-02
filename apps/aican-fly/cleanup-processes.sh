#!/bin/bash
# ============================================================================
# AiCan Fly - Resource Cleanup Script
# Resolves port conflicts and memory pressure for deployment success
# Execute before Vercel deployments to ensure clean environment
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
PORTS_TO_CLEAN=(3000 3007 3008 8080 8081 8082)
TARGET_MEMORY_THRESHOLD=75
TARGET_CPU_THRESHOLD=80

info "🧹 Starting AiCan Fly resource cleanup..."

# Function to get system resources
get_memory_usage() {
    # macOS memory calculation
    local memory_usage=$(ps -A -o %mem | awk '{s+=$1} END {print s}')
    echo ${memory_usage%%.*}
}

get_cpu_usage() {
    # Get CPU usage (simplified)
    local cpu_usage=$(ps -A -o %cpu | awk '{s+=$1} END {print s}')
    echo ${cpu_usage%%.*}
}

# Function to kill processes on specific ports
cleanup_ports() {
    info "🔌 Cleaning up port conflicts..."
    
    for port in "${PORTS_TO_CLEAN[@]}"; do
        local pid=$(lsof -ti:$port 2>/dev/null || true)
        if [ ! -z "$pid" ]; then
            warn "Killing process on port $port (PID: $pid)"
            kill -9 $pid 2>/dev/null || true
            success "Port $port cleaned"
        else
            info "Port $port is free"
        fi
    done
}

# Function to kill competing Node.js processes
cleanup_node_processes() {
    info "⚡ Cleaning up competing Node.js processes..."
    
    # Find all node processes except the current script
    local node_pids=$(ps aux | grep -E "(node|npm|next)" | grep -v "cleanup-processes.sh" | grep -v grep | awk '{print $2}' || true)
    
    if [ ! -z "$node_pids" ]; then
        warn "Found competing Node.js processes:"
        ps aux | grep -E "(node|npm|next)" | grep -v "cleanup-processes.sh" | grep -v grep || true
        
        for pid in $node_pids; do
            if [ "$pid" != "$$" ]; then  # Don't kill ourselves
                warn "Killing Node.js process PID: $pid"
                kill -15 $pid 2>/dev/null || kill -9 $pid 2>/dev/null || true
            fi
        done
        
        # Wait for graceful shutdown
        sleep 3
        success "Node.js processes cleaned"
    else
        info "No competing Node.js processes found"
    fi
}

# Function to clear npm and Next.js caches
cleanup_caches() {
    info "🗑️  Clearing caches to free memory..."
    
    # Clear npm cache
    npm cache clean --force 2>/dev/null || true
    success "NPM cache cleared"
    
    # Clear Next.js cache
    if [ -d ".next" ]; then
        rm -rf .next
        success "Next.js cache cleared"
    fi
    
    # Clear node_modules/.cache if exists
    if [ -d "node_modules/.cache" ]; then
        rm -rf node_modules/.cache
        success "Node modules cache cleared"
    fi
}

# Function to check and report resource usage
check_resources() {
    local memory_usage=$(get_memory_usage)
    local cpu_usage=$(get_cpu_usage)
    
    info "📊 Current resource usage:"
    echo "   Memory: ${memory_usage}%"
    echo "   CPU: ${cpu_usage}%"
    
    if [ $memory_usage -gt $TARGET_MEMORY_THRESHOLD ]; then
        warn "Memory usage (${memory_usage}%) exceeds target (${TARGET_MEMORY_THRESHOLD}%)"
        return 1
    fi
    
    if [ $cpu_usage -gt $TARGET_CPU_THRESHOLD ]; then
        warn "CPU usage (${cpu_usage}%) exceeds target (${TARGET_CPU_THRESHOLD}%)"
        return 1
    fi
    
    success "Resource usage within acceptable limits"
    return 0
}

# Function to kill zombie processes
cleanup_zombies() {
    info "🧟 Cleaning up zombie processes..."
    
    # Find and kill zombie processes
    local zombie_pids=$(ps aux | awk '$8 ~ /^Z/ { print $2 }' || true)
    
    if [ ! -z "$zombie_pids" ]; then
        warn "Found zombie processes: $zombie_pids"
        for pid in $zombie_pids; do
            kill -9 $pid 2>/dev/null || true
        done
        success "Zombie processes cleaned"
    else
        info "No zombie processes found"
    fi
}

# Function to free up disk space
cleanup_temp_files() {
    info "🧽 Cleaning temporary files..."
    
    # Clean npm temporary files
    rm -rf ~/.npm/_logs/* 2>/dev/null || true
    rm -rf /tmp/npm-* 2>/dev/null || true
    
    # Clean macOS temporary files
    rm -rf /tmp/AiCan* 2>/dev/null || true
    
    success "Temporary files cleaned"
}

# Main execution
main() {
    info "🚀 Starting comprehensive cleanup for AiCan Fly deployment..."
    
    # Show initial state
    info "📈 Initial resource state:"
    check_resources || true  # Don't fail if resources are high initially
    
    # Execute cleanup steps
    cleanup_ports
    cleanup_node_processes
    cleanup_zombies
    cleanup_caches
    cleanup_temp_files
    
    # Wait for system to stabilize
    info "⏳ Waiting for system to stabilize..."
    sleep 5
    
    # Final resource check
    info "📊 Final resource state:"
    if check_resources; then
        success "🎉 Cleanup successful! System ready for deployment."
        exit 0
    else
        error "⚠️  Resource usage still high after cleanup. Manual intervention may be required."
        exit 1
    fi
}

# Trap to ensure cleanup on script exit
trap 'error "Script interrupted"; exit 1' INT TERM

# Execute main function
main "$@"