#!/bin/bash

echo "🧪 Testing Agent Restart Cycle"
echo "=============================="

AICAN_ROOT="/Users/nguythe/AiCan_2.0"

# 1. Check current agents
echo -e "\n1️⃣ Current running agents:"
ps aux | grep -E "(task_processor|deployment_monitor|usage_limit)" | grep -v grep | wc -l | xargs echo "   Count:"

# 2. Simulate limit reached by creating pause marker
echo -e "\n2️⃣ Simulating usage limit reached..."
mkdir -p "$AICAN_ROOT/data"
cat > "$AICAN_ROOT/data/agents_paused.marker" << EOF
{
  "paused_at": "$(date -Iseconds)",
  "reason": "test_simulation"
}
EOF
echo "   ✅ Created pause marker"

# 3. Stop a test agent to simulate pause
echo -e "\n3️⃣ Stopping task processor to simulate pause..."
pkill -f "simple_task_processor" 2>/dev/null
sleep 2
ps aux | grep "simple_task_processor" | grep -v grep || echo "   ✅ Task processor stopped"

# 4. Remove pause marker to simulate reset
echo -e "\n4️⃣ Simulating limit reset..."
rm -f "$AICAN_ROOT/data/agents_paused.marker"
echo "   ✅ Removed pause marker"

# 5. Run emergency restart
echo -e "\n5️⃣ Running emergency restart..."
"$AICAN_ROOT/scripts/emergency_restart_agents.sh" > /tmp/restart_output.log 2>&1

# 6. Check if agents restarted
sleep 5
echo -e "\n6️⃣ Checking restart results:"
ps aux | grep -E "(task_processor|deployment_monitor|usage_limit)" | grep -v grep | wc -l | xargs echo "   Count after restart:"

# Show specific agents
echo "   Running agents:"
ps aux | grep -E "(task_processor|deployment_monitor|usage_limit)" | grep -v grep | awk '{print "   - " $11 " (PID: " $2 ")"}'

# 7. Check restart log
echo -e "\n7️⃣ Restart log summary:"
grep -E "(started|PID:|failed)" /tmp/restart_output.log | head -10

echo -e "\n✅ Test complete!"
