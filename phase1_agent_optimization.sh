#!/bin/bash

# Phase 1: Agent Optimization - Scientific Reduction (82 → 8 Critical Agents)
# Tu Authorized Implementation Based on Brooks's Law Analysis

echo "🔬 Phase 1: Agent Optimization Starting..."
echo "📊 Current State: 77 processes → Target: 8 critical agents"

# Critical agents to retain (identified by scientific analysis)
CRITICAL_AGENTS=(
    "supervisor_agent_runner.py"     # Core system supervision
    "agent_spiderman.py"             # Hallucination detection  
    "s2_synergy_system.py"           # S² coordination
    "enhanced_0bs_agent.py"          # Verification monitoring
    "core_dev_agent_runner.py"       # Development operations
    "infrastructure_security_runner.py"  # Security monitoring
    "aws_well_architected_monitor.py"    # Architecture compliance
    "s2_sre_dashboard_automation.py"     # Dashboard updates
)

echo "🎯 Identifying non-critical processes for optimization..."

# Get all agent processes
ALL_AGENT_PIDS=$(ps aux | grep "python.*devage\|aican\|s2_" | grep -v grep | awk '{print $2}')

# Identify processes to gracefully shutdown
PROCESSES_TO_OPTIMIZE=()

for pid in $ALL_AGENT_PIDS; do
    PROCESS_CMD=$(ps -p $pid -o command= 2>/dev/null)
    
    # Check if this process is critical
    KEEP_PROCESS=false
    for critical in "${CRITICAL_AGENTS[@]}"; do
        if [[ "$PROCESS_CMD" == *"$critical"* ]]; then
            KEEP_PROCESS=true
            echo "✅ Retaining critical: $critical (PID: $pid)"
            break
        fi
    done
    
    # If not critical, mark for optimization
    if [ "$KEEP_PROCESS" = false ]; then
        PROCESSES_TO_OPTIMIZE+=($pid)
        echo "📉 Marked for optimization: $PROCESS_CMD (PID: $pid)"
    fi
done

echo ""
echo "📊 Optimization Summary:"
echo "   Critical agents retained: ${#CRITICAL_AGENTS[@]}"
echo "   Processes to optimize: ${#PROCESSES_TO_OPTIMIZE[@]}"
echo ""

# Graceful shutdown of non-critical processes
echo "🔄 Executing graceful optimization..."

for pid in "${PROCESSES_TO_OPTIMIZE[@]}"; do
    echo "   Optimizing process $pid..."
    kill -TERM $pid 2>/dev/null
    sleep 1
    
    # Force kill if still running after 3 seconds
    if kill -0 $pid 2>/dev/null; then
        sleep 2
        if kill -0 $pid 2>/dev/null; then
            echo "   Force optimization for $pid"
            kill -KILL $pid 2>/dev/null
        fi
    fi
done

# Wait for optimization to complete
sleep 3

# Verify optimization results
FINAL_COUNT=$(ps aux | grep "python.*devage\|aican\|s2_" | grep -v grep | wc -l)
echo ""
echo "✅ Phase 1 Optimization Complete"
echo "📊 Final agent count: $FINAL_COUNT"
echo "🎯 Target achieved: $([ $FINAL_COUNT -le 10 ] && echo "SUCCESS" || echo "PARTIAL - May need manual verification")"

# Update metrics
echo "📈 Updating system metrics..."
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%S")

# Create optimization results
cat > /Users/nguythe/AiCan_2.0/.s2_metrics/optimization_results.json << EOF
{
  "timestamp": "$TIMESTAMP",
  "phase": "1_agent_optimization", 
  "optimization_type": "brooks_law_reduction",
  "before": {
    "total_processes": $(echo ${#ALL_AGENT_PIDS[@]}),
    "communication_paths": 3321
  },
  "after": {
    "total_processes": $FINAL_COUNT,
    "communication_paths": $(( $FINAL_COUNT * ($FINAL_COUNT - 1) / 2 ))
  },
  "critical_agents_retained": [
$(printf '    "%s",\n' "${CRITICAL_AGENTS[@]}" | sed '$s/,$//')
  ],
  "optimization_success": $([ $FINAL_COUNT -le 10 ] && echo "true" || echo "false"),
  "next_phase": "foundation_fixes"
}
EOF

echo "📋 Phase 1 results saved to .s2_metrics/optimization_results.json"
echo ""
echo "🚀 Ready for Phase 2: Foundation fixes (hallucination reduction)"
echo "   Target: 189 → <50 hallucinations"
echo "   Target: 53.6% → 75% accuracy"