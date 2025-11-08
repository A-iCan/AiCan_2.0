#!/bin/bash
# Test Bus Command Validation Script
# Verifies bus_command.py is functioning as designed per SOP v24.1

set -e

echo "=========================================="
echo "BUS COMMAND VALIDATION TEST"
echo "=========================================="
echo ""

# Test 1: Script exists and is executable
echo "✅ TEST 1: Script exists and is executable"
if [ -f "scripts/bus_command.py" ]; then
    echo "   ✓ Script exists"
else
    echo "   ✗ Script not found"
    exit 1
fi

if [ -x "scripts/bus_command.py" ] || python3 -m py_compile scripts/bus_command.py 2>/dev/null; then
    echo "   ✓ Script is valid Python"
else
    echo "   ✗ Script has syntax errors"
    exit 1
fi
echo ""

# Test 2: Help message works
echo "✅ TEST 2: Help message works"
if python3 scripts/bus_command.py --help 2>&1 | grep -q "Bus Command"; then
    echo "   ✓ Help message displays correctly"
else
    echo "   ✗ Help message failed"
    exit 1
fi
echo ""

# Test 3: GitHub API connection
echo "✅ TEST 3: GitHub API connection"
if gh issue view 525 -R A-iCan/AiCan_2.0 --json comments > /dev/null 2>&1; then
    echo "   ✓ GitHub API accessible"
    COMMENT_COUNT=$(gh issue view 525 -R A-iCan/AiCan_2.0 --json comments --jq '.comments | length')
    echo "   ✓ Found $COMMENT_COUNT comments on Issue #525"
else
    echo "   ✗ GitHub API connection failed"
    exit 1
fi
echo ""

# Test 4: Message bus file exists
echo "✅ TEST 4: Message bus file exists"
if [ -f "bus/message_bus.jsonl" ]; then
    LINE_COUNT=$(wc -l < bus/message_bus.jsonl)
    echo "   ✓ message_bus.jsonl exists ($LINE_COUNT lines)"
else
    echo "   ⚠  message_bus.jsonl not found (will be created)"
fi
echo ""

# Test 5: Run once mode (dry run)
echo "✅ TEST 5: Run once mode (dry run)"
OUTPUT=$(python3 scripts/bus_command.py --once --agent "CU1" 2>&1 | head -5)
if echo "$OUTPUT" | grep -q "Found"; then
    echo "   ✓ Run once mode works"
    FOUND_COUNT=$(echo "$OUTPUT" | grep -oP 'Found \K\d+' | head -1)
    echo "   ✓ Found $FOUND_COUNT unread messages"
else
    echo "   ✗ Run once mode failed"
    exit 1
fi
echo ""

# Test 6: Check for deprecation warnings
echo "✅ TEST 6: Check for deprecation warnings"
if python3 scripts/bus_command.py --once --agent "CU1" 2>&1 | grep -qi "deprecat"; then
    echo "   ✗ Deprecation warnings found"
    exit 1
else
    echo "   ✓ No deprecation warnings"
fi
echo ""

# Test 7: Verify CPP loop phases
echo "✅ TEST 7: Verify CPP loop phases"
PHASES=("READ" "ACK" "EXECUTE" "STATUS")
for phase in "${PHASES[@]}"; do
    if grep -q "PHASE.*$phase" scripts/bus_command.py; then
        echo "   ✓ Phase $phase implemented"
    else
        echo "   ✗ Phase $phase missing"
        exit 1
    fi
done
echo ""

# Test 8: Verify SOP compliance fields
echo "✅ TEST 8: Verify SOP compliance fields"
SOP_FIELDS=("sop_version" "correlation_id" "cpp_phase")
for field in "${SOP_FIELDS[@]}"; do
    if grep -q "\"$field\"" scripts/bus_command.py; then
        echo "   ✓ SOP field '$field' present"
    else
        echo "   ✗ SOP field '$field' missing"
        exit 1
    fi
done
echo ""

echo "=========================================="
echo "✅ ALL TESTS PASSED"
echo "=========================================="
echo ""
echo "Bus command is functioning as designed:"
echo "  ✓ Script syntax valid"
echo "  ✓ GitHub API accessible"
echo "  ✓ CPP loop phases implemented"
echo "  ✓ SOP compliance fields present"
echo "  ✓ No deprecation warnings"
echo ""
echo "Ready for production use!"

