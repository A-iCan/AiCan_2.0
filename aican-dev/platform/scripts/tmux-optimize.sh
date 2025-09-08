#!/usr/bin/env bash
# ™ Resource-Aware tmux Cockpit for AiCan Dev Platform
# Optimized for GPU/CPU monitoring with intelligent task queuing

SESSION="aican-opt"
PLATFORM_ROOT="/Users/nguythe/AiCan_2.0/aican-dev"
MAX_PARALLEL=${MAX_PARALLEL:-2}
CHECK_INTERVAL=${CHECK_INTERVAL:-1}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 Starting Resource-Aware AiCan Dev Cockpit${NC}"
echo "================================================="

# Kill existing session if it exists
tmux kill-session -t $SESSION 2>/dev/null || true

# Create main session with platform monitoring
echo -e "${YELLOW}Setting up monitoring panes...${NC}"
tmux new-session -d -s $SESSION -n platform -c "$PLATFORM_ROOT"

# Pane 1: AiCan Hub & Agent Status
tmux send-keys -t $SESSION:platform "clear && echo '🏗️  AiCan Platform Hub Monitor' && echo '============================'" C-m
tmux send-keys -t $SESSION:platform "watch -n5 'echo \"Agent Status:\"; ps aux | grep -E \"(code_quality|workflow|general_purpose|email_triage|notion_integration)\" | grep python3 | grep -v grep | wc -l; echo; echo \"Active Processes:\"; pm2 status 2>/dev/null || echo \"PM2 not active\"'" C-m

# Split for Fly app monitoring
tmux split-window -h -t $SESSION:platform -c "$PLATFORM_ROOT/apps/aican-fly"
tmux send-keys -t $SESSION:platform.1 "clear && echo '📱 AiCan Fly Application Monitor' && echo '=============================='" C-m
tmux send-keys -t $SESSION:platform.1 "watch -n3 'echo \"App Status:\"; curl -s http://localhost:3000/api/health 2>/dev/null || echo \"App offline\"; echo; echo \"Recent Activity:\"; tail -5 logs/*.log 2>/dev/null || echo \"No recent logs\"'" C-m

# Split for GPU/CPU monitoring
tmux split-window -v -t $SESSION:platform.1 -c "$PLATFORM_ROOT"
tmux send-keys -t $SESSION:platform.2 "clear && echo '📊 Resource Monitor' && echo '================'" C-m

# Check if nvidia-smi is available for GPU monitoring
if command -v nvidia-smi >/dev/null 2>&1; then
    tmux send-keys -t $SESSION:platform.2 "watch -n2 'echo \"GPU Status:\"; nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu --format=csv,noheader,nounits 2>/dev/null || echo \"No GPU detected\"; echo; echo \"CPU Status:\"; top -l1 | grep \"CPU usage\" | head -1; echo; echo \"Memory:\"; top -l1 | grep PhysMem | head -1'" C-m
else
    tmux send-keys -t $SESSION:platform.2 "watch -n2 'echo \"System Resources:\"; echo \"CPU Usage:\"; top -l1 | grep \"CPU usage\" | head -1; echo; echo \"Memory Usage:\"; top -l1 | grep PhysMem | head -1; echo; echo \"Load Average:\"; uptime'" C-m
fi

# Split for Synergy Hub monitoring
tmux split-window -h -t $SESSION:platform.2 -c "$PLATFORM_ROOT"
tmux send-keys -t $SESSION:platform.3 "clear && echo '🌀 Synergy Hub Monitor' && echo '===================='" C-m
tmux send-keys -t $SESSION:platform.3 "watch -n3 'echo \"Synergy Hub Status:\"; pm2 logs aican-hub --lines 5 2>/dev/null || echo \"Hub offline\"; echo; echo \"Collab Agents:\"; pm2 logs aican-collab --lines 3 2>/dev/null || echo \"Collab offline\"; echo; echo \"Sidecars:\"; pm2 logs aican-sidecar-1 --lines 3 2>/dev/null || echo \"Sidecar-1 offline\"'" C-m

# Split for ML task scheduler with intelligent queuing
tmux split-window -v -t $SESSION:platform.3 -c "$PLATFORM_ROOT/platform/automation"
tmux send-keys -t $SESSION:platform.4 "clear && echo '🧠 ML Task Scheduler' && echo '=================='" C-m

# Create ML task scheduler script
cat > "$PLATFORM_ROOT/platform/automation/task_scheduler.py" << 'PYTHON_EOF'
#!/usr/bin/env python3
import asyncio
import json
import psutil
import subprocess
import time
from datetime import datetime

class ResourceAwareScheduler:
    def __init__(self, max_parallel=2):
        self.max_parallel = max_parallel
        self.running_tasks = []
        self.task_queue = []

    def check_resources(self):
        cpu_percent = psutil.cpu_percent(interval=1)
        memory_percent = psutil.virtual_memory().percent

        # Conservative thresholds for stability
        cpu_ok = cpu_percent < 80
        memory_ok = memory_percent < 85

        return cpu_ok and memory_ok

    async def run_ml_optimization_demo(self):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 🧠 Starting ML optimization demo...")

        tasks = [
            "python3 ml_workflow_optimizer.py",
            "python3 advanced_workflow_orchestrator.py"
        ]

        for task in tasks:
            if len(self.running_tasks) >= self.max_parallel:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] ⏳ Queue full, waiting...")
                await asyncio.sleep(5)
                continue

            if not self.check_resources():
                print(f"[{datetime.now().strftime('%H:%M:%S')}] 🔥 Resources constrained, delaying...")
                await asyncio.sleep(10)
                continue

            print(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ Executing: {task}")
            proc = await asyncio.create_subprocess_shell(
                task,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            self.running_tasks.append(proc)
            await asyncio.sleep(2)  # Brief delay between starts

        # Wait for completion
        for proc in self.running_tasks:
            await proc.wait()

        print(f"[{datetime.now().strftime('%H:%M:%S')}] 🎉 All ML tasks completed!")

if __name__ == "__main__":
    scheduler = ResourceAwareScheduler(max_parallel=2)
    asyncio.run(scheduler.run_ml_optimization_demo())
PYTHON_EOF

chmod +x "$PLATFORM_ROOT/platform/automation/task_scheduler.py"

# Start the task scheduler
tmux send-keys -t $SESSION:platform.4 "python3 task_scheduler.py" C-m

# Create window 2: Agent Development & Testing
tmux new-window -t $SESSION -n agents -c "$PLATFORM_ROOT/platform/agents"
tmux send-keys -t $SESSION:agents "clear && echo '🤖 Agent Development Environment' && echo '=============================='" C-m
tmux send-keys -t $SESSION:agents "echo 'Available commands:'; echo '  python3 code_quality_researcher.py  # Test code quality agent'; echo '  python3 workflow_manager.py         # Test workflow manager'; echo '  python3 general_purpose.py          # Test general purpose agent'; echo" C-m

# Split for agent health monitoring
tmux split-window -v -t $SESSION:agents
tmux send-keys -t $SESSION:agents.1 "clear && echo '🔍 Agent Health Monitor' && echo '====================='" C-m
tmux send-keys -t $SESSION:agents.1 "watch -n10 'echo \"Agent Health Check:\"; for port in 8101 8102 8104 8105 8106; do echo -n \"Port \$port: \"; curl -s --connect-timeout 3 \"http://localhost:\$port/health\" >/dev/null && echo \"✅ OK\" || echo \"❌ DOWN\"; done'" C-m

# Create window 3: Performance Analytics
tmux new-window -t $SESSION -n analytics -c "$PLATFORM_ROOT"
tmux send-keys -t $SESSION:analytics "clear && echo '📈 Performance Analytics Dashboard' && echo '================================'" C-m

# Create performance monitoring script
cat > "$PLATFORM_ROOT/platform/scripts/performance_monitor.py" << 'PYTHON_EOF'
#!/usr/bin/env python3
import psutil
import time
import json
from datetime import datetime

def collect_metrics():
    return {
        'timestamp': datetime.now().isoformat(),
        'cpu_percent': psutil.cpu_percent(interval=1),
        'memory_percent': psutil.virtual_memory().percent,
        'disk_io': dict(psutil.disk_io_counters()._asdict()) if psutil.disk_io_counters() else {},
        'network_io': dict(psutil.net_io_counters()._asdict()) if psutil.net_io_counters() else {},
        'load_average': psutil.getloadavg() if hasattr(psutil, 'getloadavg') else [0,0,0],
        'active_connections': len(psutil.net_connections()),
        'python_processes': len([p for p in psutil.process_iter() if 'python' in p.name().lower()])
    }

def main():
    print("🔄 Starting continuous performance monitoring...")
    print("Press Ctrl+C to stop")

    try:
        while True:
            metrics = collect_metrics()
            print(f"\n[{metrics['timestamp'][:19]}] System Status:")
            print(f"  CPU: {metrics['cpu_percent']:.1f}%")
            print(f"  Memory: {metrics['memory_percent']:.1f}%")
            print(f"  Load Avg: {metrics['load_average'][0]:.2f}")
            print(f"  Python Processes: {metrics['python_processes']}")
            print(f"  Network Connections: {metrics['active_connections']}")

            # Warning thresholds
            if metrics['cpu_percent'] > 80:
                print("  ⚠️  HIGH CPU USAGE!")
            if metrics['memory_percent'] > 85:
                print("  ⚠️  HIGH MEMORY USAGE!")

            time.sleep(5)

    except KeyboardInterrupt:
        print("\n✅ Monitoring stopped")

if __name__ == "__main__":
    main()
PYTHON_EOF

chmod +x "$PLATFORM_ROOT/platform/scripts/performance_monitor.py"

tmux send-keys -t $SESSION:analytics "python3 platform/scripts/performance_monitor.py" C-m

# Configure tmux status bar with resource info
tmux set-option -t $SESSION status on
tmux set-option -t $SESSION status-position bottom
tmux set-option -t $SESSION status-bg colour235
tmux set-option -t $SESSION status-fg colour136
tmux set-option -t $SESSION status-left-length 50
tmux set-option -t $SESSION status-right-length 100
tmux set-option -t $SESSION status-left "#[fg=colour233,bg=colour136,bold] AiCan Dev Optimized #[fg=colour136,bg=colour235,nobold]"

# Dynamic resource status (requires periodic updates)
tmux set-option -t $SESSION status-right "#[fg=colour136]CPU: #(top -l1 | grep 'CPU usage' | awk '{print $3}' | cut -d% -f1)% | MEM: #(top -l1 | grep PhysMem | awk '{print $2}' | cut -dM -f1)MB | %H:%M:%S"

# Set refresh interval for status bar
tmux set-option -t $SESSION status-interval 5

# Activity monitoring
tmux set-option -t $SESSION monitor-activity on
tmux set-option -t $SESSION visual-activity on

# Key bindings for quick navigation
tmux bind-key -t $SESSION r source-file ~/.tmux.conf \; display-message "Config reloaded"
tmux bind-key -t $SESSION h select-pane -L
tmux bind-key -t $SESSION j select-pane -D
tmux bind-key -t $SESSION k select-pane -U
tmux bind-key -t $SESSION l select-pane -R

# Set default window
tmux select-window -t $SESSION:platform

echo -e "${GREEN}✅ Resource-aware cockpit created successfully!${NC}"
echo
echo -e "${PURPLE}Quick Commands:${NC}"
echo -e "  ${YELLOW}tmux attach -t $SESSION${NC}     # Enter the cockpit"
echo -e "  ${YELLOW}tmux kill-session -t $SESSION${NC}  # Stop the cockpit"
echo
echo -e "${BLUE}Windows Available:${NC}"
echo -e "  ${YELLOW}platform${NC}  - Main monitoring (Hub, Fly App, Resources, Synergy, ML Tasks)"
echo -e "  ${YELLOW}agents${NC}    - Agent development and health monitoring"
echo -e "  ${YELLOW}analytics${NC} - Performance analytics and system metrics"
echo
echo -e "${GREEN}🎯 Attaching to optimized cockpit...${NC}"

# Auto-attach to session
tmux attach-session -t $SESSION
