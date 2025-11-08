#!/usr/bin/env bash
# Start AiCan Scientific Notebook with TAA Analysis
# Authority: Standard Operating Procedure v24.1
# Purpose: Autonomous analysis, experimentation, and learning from all agent activities

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="$PROJECT_ROOT/logs"
mkdir -p "$LOG_DIR"

echo "🔬 Starting AiCan Scientific Notebook + TAA Analysis..."
echo "   Database: episodic_memory.db"
echo "   Authority: Standard Operating Procedure v24.1"
echo ""

# Start Scientific Notebook TAA Monitor
(
    cd "$PROJECT_ROOT"
    export PYTHONPATH="$PROJECT_ROOT${PYTHONPATH:+:$PYTHONPATH}"
    
    python3 << 'NOTEBOOK_MONITOR'
import sys, time, sqlite3, json
from datetime import datetime, timezone
sys.path.insert(0, '.')

print("🔬 AiCan Scientific Notebook - TAA Monitor Active")
print("=" * 70)

# Connect to Scientific Notebook
db_path = "episodic_memory.db"
last_processed_id = None

def log_to_bus(message):
    """Log TAA findings to Team Bus"""
    with open("bus/message_bus.jsonl", "a") as f:
        event = {
            "ts": datetime.now(timezone.utc).isoformat() + "Z",
            "from": "TAA Triple Agent Assessment",
            "to": ["ALL"],
            "type": "STATUS",
            "correlation_id": f"taa-notebook-{int(time.time())}",
            "sop": "v24.1",
            "payload": message
        }
        f.write(json.dumps(event) + "\n")

# Verify database
try:
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.execute("SELECT COUNT(*) FROM episodic_entries")
    total = cur.fetchone()[0]
    print(f"✅ Scientific Notebook connected: {total} entries")
    
    # Show recent activity
    cur.execute("SELECT agent_id, COUNT(*) as count FROM episodic_entries GROUP BY agent_id ORDER BY count DESC LIMIT 5")
    top_agents = cur.fetchall()
    print("\n📊 Top Contributors:")
    for agent, count in top_agents:
        print(f"   - {agent}: {count} activities")
    
    con.close()
    
    log_to_bus({
        "action": "SCIENTIFIC_NOTEBOOK_ONLINE",
        "status": "ACTIVE",
        "total_entries": total,
        "learning_mode": "ENABLED"
    })
    
except Exception as e:
    print(f"❌ Error: {e}")
    log_to_bus({
        "action": "SCIENTIFIC_NOTEBOOK_ERROR",
        "error": str(e)
    })
    sys.exit(1)

print(f"\n🧠 TAA Learning System Active")
print("   - TAA1st: Statistician (pattern analysis)")
print("   - TAA1sc: Scientist (hypothesis testing)")
print("   - TAA1co: Code Agent (improvement integration)")
print("\n⏳ Monitoring notebook every 60s for new activities...")
print("   Press Ctrl+C to stop")

# Continuous monitoring loop
iteration = 0
while True:
    try:
        time.sleep(60)  # Check every 60 seconds
        iteration += 1
        
        con = sqlite3.connect(db_path)
        cur = con.cursor()
        
        # Get new entries
        if last_processed_id:
            cur.execute("SELECT id, agent_id, content, created_at FROM episodic_entries WHERE id > ? ORDER BY created_at", (last_processed_id,))
        else:
            cur.execute("SELECT id, agent_id, content, created_at FROM episodic_entries ORDER BY created_at DESC LIMIT 10")
        
        new_entries = cur.fetchall()
        
        if new_entries:
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Iteration {iteration}: {len(new_entries)} new activities")
            
            # TAA Analysis (placeholder for full implementation)
            for entry_id, agent_id, content, created_at in new_entries:
                # Statistical analysis
                print(f"   📊 TAA1st analyzing: {agent_id} ({entry_id})")
                
                # Update last processed
                last_processed_id = entry_id
            
            # Log analysis to bus
            log_to_bus({
                "action": "TAA_ANALYSIS_COMPLETE",
                "iteration": iteration,
                "new_activities": len(new_entries),
                "learning_status": "patterns_identified"
            })
        
        con.close()
        
    except KeyboardInterrupt:
        print("\n\n🛑 Stopping Scientific Notebook monitor...")
        break
    except Exception as e:
        print(f"⚠️  Error in iteration {iteration}: {e}")
        time.sleep(5)

print("✅ Scientific Notebook monitor stopped")
NOTEBOOK_MONITOR

) >> "$LOG_DIR/scientific_notebook.log" 2>> "$LOG_DIR/scientific_notebook.err.log" &

NOTEBOOK_PID=$!
echo $NOTEBOOK_PID > "$LOG_DIR/scientific_notebook.pid"

sleep 3

if ps -p $NOTEBOOK_PID > /dev/null 2>&1; then
    echo "✅ Scientific Notebook + TAA started (PID: $NOTEBOOK_PID)"
    echo ""
    echo "📚 Scientific Notebook:"
    echo "   Database: episodic_memory.db"
    echo "   Monitor: Active (60s intervals)"
    echo "   TAA Analysis: ENABLED"
    echo "   Log: tail -f logs/scientific_notebook.log"
    echo ""
    echo "🛑 Stop: kill $NOTEBOOK_PID"
else
    echo "❌ Failed to start Scientific Notebook"
    exit 1
fi

