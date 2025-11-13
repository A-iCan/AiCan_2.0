#!/bin/bash
#
# AiCan Service Stopper
#

PID_DIR="/tmp/aican_pids"

echo "======================================================================="
echo "⏸️  Stopping AiCan 2.0 Services"
echo "======================================================================="
echo ""

for service in metrics_server orchestrator core_agents; do
    pid_file="$PID_DIR/${service}.pid"

    if [ -f "$pid_file" ]; then
        pid=$(cat "$pid_file")

        if kill -0 $pid 2>/dev/null; then
            echo "Stopping $service (PID $pid)..."
            kill $pid
            sleep 1

            # Force kill if still running
            if kill -0 $pid 2>/dev/null; then
                echo "  Force killing..."
                kill -9 $pid
            fi

            echo "  ✅ Stopped"
        else
            echo "$service already stopped"
        fi

        rm -f "$pid_file"
    else
        echo "$service not running (no PID file)"
    fi
done

echo ""
echo "======================================================================="
echo "✅ All Services Stopped"
echo "======================================================================="
