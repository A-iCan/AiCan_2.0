#!/bin/bash
# Test Bus Command CPP Loop
# Tests the full Coordination Pattern Protocol implementation

set -e

echo "=========================================================="
echo "BUS COMMAND CPP LOOP TEST"
echo "=========================================================="
echo ""

# Test 1: Run once mode
echo "TEST 1: Run once mode"
echo "----------------------------------------------------------"
python3 scripts/bus_command.py --once --agent "CU1 (Cursor 1)" 2>&1 | head -30
echo ""

# Test 2: Check if it reads GitHub messages
echo "TEST 2: GitHub message reading"
echo "----------------------------------------------------------"
python3 << 'PYTHON_EOF'
import sys
sys.path.insert(0, 'scripts')
from bus_command import BusCommand

bus = BusCommand(agent_name="CU1 (Cursor 1)")
messages = bus.read_all_unread_messages()
print(f"✅ Read {len(messages)} unread messages")
if messages:
    print(f"   Sample: {messages[0].get('type')} from {messages[0].get('from')}")
PYTHON_EOF
echo ""

# Test 3: Check ACK functionality
echo "TEST 3: ACK functionality"
echo "----------------------------------------------------------"
python3 << 'PYTHON_EOF'
import sys
sys.path.insert(0, 'scripts')
from bus_command import BusCommand

bus = BusCommand(agent_name="CU1 (Cursor 1)")
test_message = {
    'type': 'COORDINATION',
    'correlation_id': 'test-ack-123',
    'from': 'Test Agent',
    'to': ['CU1', 'ALL'],
    'body': 'Test message'
}

should_process = bus.should_process(test_message)
print(f"✅ Should process: {should_process}")
if should_process:
    print("   ✅ Message will be ACKed")
else:
    print("   ❌ Message will be skipped")
PYTHON_EOF
echo ""

echo "=========================================================="
echo "✅ TEST COMPLETE"
echo "=========================================================="

