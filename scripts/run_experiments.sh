#!/bin/bash
#
# Jules Experiment Batch Executor
# Processes hypothesis queue and creates up to 300 PRs/day
#
# SOP v24.1 Compliance:
# - Event-driven (not polling)
# - Capacity-aware (300/day hard limit)
# - PR-only changes (no direct pushes)
# - Statistical validation required

set -euo pipefail

# Configuration
JULES_CONFIG=".jules/config.json"
BACKLOG="automation/hypotheses/queue.jsonl"
MAX_EXPERIMENTS=300
CONCURRENT=60

echo "🚀 Jules Experiment Batch Executor"
echo "=================================="
echo

# Check prerequisites
if [ ! -f "$JULES_CONFIG" ]; then
    echo "❌ Jules config not found: $JULES_CONFIG"
    exit 1
fi

if [ ! -f "$BACKLOG" ]; then
    echo "❌ Hypothesis queue not found: $BACKLOG"
    echo "   Run: python3 aican/agents/hypothesis_generator.py"
    exit 1
fi

# Count hypotheses
HYPOTHESIS_COUNT=$(wc -l < "$BACKLOG" | awk '{print $1}')
echo "📊 Found $HYPOTHESIS_COUNT hypotheses in queue"

if [ "$HYPOTHESIS_COUNT" -eq 0 ]; then
    echo "⚠️  No hypotheses to process"
    exit 0
fi

# Check Jules capacity
echo
echo "🔍 Checking Jules capacity..."

python3 <<'CAPACITY_CHECK'
import sys
sys.path.insert(0, '.')
from aican.agents.jules_integration import JulesClient

client = JulesClient()
status = client.get_capacity_status()

print(f"   Daily Limit: {status['daily_limit']}")
print(f"   Used Today: {status['used_today']}")
print(f"   Remaining: {status['remaining_today']}")
print()

if not status['has_capacity']:
    print("❌ No Jules capacity remaining today")
    print("   Capacity resets at midnight UTC")
    sys.exit(1)

if status['remaining_today'] < 10:
    print(f"⚠️  Low capacity: {status['remaining_today']} tasks remaining")
CAPACITY_CHECK

if [ $? -ne 0 ]; then
    exit 1
fi

echo "✅ Jules capacity available"
echo

# Determine batch size (min of queue size, capacity, max)
BATCH_SIZE=$HYPOTHESIS_COUNT
if [ "$BATCH_SIZE" -gt "$MAX_EXPERIMENTS" ]; then
    BATCH_SIZE=$MAX_EXPERIMENTS
fi

echo "📦 Processing batch of $BATCH_SIZE experiments"
echo "   Concurrency: $CONCURRENT"
echo

# Execute experiments via Jules
python3 <<EXPERIMENT_BATCH
import sys
import json
from pathlib import Path
sys.path.insert(0, '.')
from aican.agents.jules_integration import JulesClient

# Read hypotheses from queue
backlog_path = Path("$BACKLOG")
with open(backlog_path) as f:
    hypotheses = [json.loads(line) for line in f if line.strip()]

# Limit to batch size
batch_size = min(len(hypotheses), $BATCH_SIZE)
batch = hypotheses[:batch_size]

print(f"🧪 Dispatching {batch_size} experiments to Jules...")
print()

# Initialize Jules client
client = JulesClient()

results = []
success_count = 0
error_count = 0

for i, hypothesis in enumerate(batch, 1):
    h_id = hypothesis.get('id', f'hypothesis-{i}')
    change = hypothesis.get('change', 'Unknown change')
    file = hypothesis.get('file', 'Unknown file')
    test_cmd = hypothesis.get('test_cmd', 'pytest')
    
    # Build Jules prompt
    prompt = f"""Experiment: {h_id}

Target: {file}
Change: {change}

Instructions:
1. Implement the proposed change in {file}
2. Run validation: {test_cmd}
3. If tests pass, commit with message: "Experiment {h_id}: {change}"
4. If tests fail, document failure reason

Expected benefit: {hypothesis.get('expected_benefit', 'Not specified')}

Requirements:
- Maintain or improve test coverage
- Preserve all existing functionality (zero regression)
- Follow existing code style
- Add/update docstrings if applicable
"""
    
    title = f"[Experiment] {h_id}: {change[:60]}"
    
    # Dispatch to Jules
    result = client.dispatch_task(
        prompt=prompt,
        title=title
    )
    
    results.append({
        'hypothesis_id': h_id,
        'status': result.status,
        'session_id': result.session_id,
        'error': result.error
    })
    
    if result.status == "success":
        print(f"✅ [{i}/{batch_size}] Dispatched: {h_id}")
        print(f"    Session: {result.session_id}")
        success_count += 1
    else:
        print(f"❌ [{i}/{batch_size}] Failed: {h_id}")
        print(f"    Error: {result.error}")
        error_count += 1
    
    # Respect rate limits
    import time
    time.sleep(0.5)

print()
print(f"📊 Batch Summary:")
print(f"   Total: {batch_size}")
print(f"   Success: {success_count}")
print(f"   Errors: {error_count}")
print()

# Archive processed hypotheses
if success_count > 0:
    archive_path = Path("automation/hypotheses/archive")
    archive_path.mkdir(parents=True, exist_ok=True)
    
    from datetime import datetime
    archive_file = archive_path / f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jsonl"
    
    with open(archive_file, 'w') as f:
        for h in batch:
            f.write(json.dumps(h) + '\\n')
    
    # Remove from queue
    remaining = hypotheses[batch_size:]
    with open(backlog_path, 'w') as f:
        for h in remaining:
            f.write(json.dumps(h) + '\\n')
    
    print(f"📁 Archived {batch_size} hypotheses to {archive_file}")
    print(f"   Remaining in queue: {len(remaining)}")

print()
print(f"🎯 Experiments dispatched successfully")
print(f"   Monitor PRs at: https://github.com/A-iCan/AiCan_2.0/pulls")
print(f"   Jules dashboard: https://jules.google.com")

# Exit with error if all failed
if success_count == 0:
    sys.exit(1)
EXPERIMENT_BATCH

exit_code=$?

echo
if [ $exit_code -eq 0 ]; then
    echo "✅ Experiment batch complete"
else
    echo "❌ Experiment batch failed"
fi

exit $exit_code

