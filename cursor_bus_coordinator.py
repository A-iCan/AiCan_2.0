#!/usr/bin/env python3
"""
Cursor IDE Team Bus Coordinator
Equivalent to Claude Code's /bus command for Cursor User 1

Usage:
    python3 cursor_bus_coordinator.py                    # Read Team Bus
    python3 cursor_bus_coordinator.py "message"          # Post message
    python3 cursor_bus_coordinator.py --verify           # Verify functionality

SOP v22.2.3 Compliant - 100% Full Agent Names
"""

import subprocess
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# Configuration
TEAM_BUS_REPO = "A-iCan/AiCan_2.0"
TEAM_BUS_ISSUE = "216"
AGENT_NAME = "Cursor User 1"
LOCAL_BUS_FILE = Path("/Users/nguythe/DevAge/bus/message_bus.jsonl")
STATE_FILE = Path("/tmp/cursor_bus_state.json")


def get_timestamp():
    """Get current UTC timestamp in ISO 8601 format"""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_command(cmd, capture_output=True):
    """Run shell command and return output"""
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=capture_output,
            text=True,
            timeout=30
        )
        return result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired:
        return None, "Command timeout after 30 seconds", 1
    except Exception as e:
        return None, str(e), 1


def read_team_bus():
    """
    Phase 1: READ - Get latest Team Bus state
    Returns last 10 comments from Issue #216
    """
    print(f"[{get_timestamp()}] Reading Team Bus (Issue #{TEAM_BUS_ISSUE})...")

    cmd = f'gh issue view {TEAM_BUS_ISSUE} -R {TEAM_BUS_REPO} --json comments | jq -r \'.comments[-10:] | .[] | "[\\(.createdAt)] \\(.author.login): \\(.body[0:150])..."\''
    stdout, stderr, code = run_command(cmd)

    if code != 0:
        print(f"❌ Error reading Team Bus: {stderr}")
        return False

    print("\n=== Last 10 Team Bus Messages ===")
    print(stdout)
    print("=================================\n")

    # Also read local bus
    if LOCAL_BUS_FILE.exists():
        with open(LOCAL_BUS_FILE, 'r') as f:
            lines = f.readlines()
            print(f"Local bus: {len(lines)} total messages")
            # Show last 5
            for line in lines[-5:]:
                try:
                    msg = json.loads(line)
                    print(f"  [{msg.get('timestamp', 'N/A')}] {msg.get('from', 'Unknown')}")
                except:
                    pass

    return True


def post_to_team_bus(message):
    """
    Phase 2: ACK/POST - Post message to Team Bus
    """
    timestamp = get_timestamp()
    correlation_id = f"cursor-user-1-bus-{int(datetime.now().timestamp())}"

    # Create structured message
    body = f"""## ✅ [KEYPOINT] Cursor User 1 - Team Bus Message

**From:** {AGENT_NAME}
**Correlation:** {correlation_id}
**Timestamp:** {timestamp}
**SOP:** v22.2.3 (100% Compliance)

---

{message}

---

**Posted via:** cursor_bus_coordinator.py
"""

    print(f"[{timestamp}] Posting to Team Bus...")

    # Use gh CLI to post
    cmd = f'gh issue comment {TEAM_BUS_ISSUE} -R {TEAM_BUS_REPO} --body {json.dumps(body)}'
    stdout, stderr, code = run_command(cmd)

    if code != 0:
        print(f"❌ Error posting to Team Bus: {stderr}")
        return False

    print(f"✅ Posted to Team Bus successfully")
    print(f"   Correlation: {correlation_id}")

    # Update local state
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_FILE, 'w') as f:
        json.dump({
            "last_post": timestamp,
            "correlation_id": correlation_id,
            "agent": AGENT_NAME,
            "message_preview": message[:100]
        }, f, indent=2)

    return True


def verify_functionality():
    """
    Adversarial verification - Test all claims
    Per CONTEXT principle: Test actual functionality, not structure
    """
    print("\n🔬 ADVERSARIAL VERIFICATION - CONTEXT Principle\n")

    tests_passed = 0
    tests_total = 0

    # Test 1: gh CLI availability
    tests_total += 1
    print("Test 1: gh CLI available...")
    stdout, stderr, code = run_command("command -v gh")
    if code == 0:
        print("  ✅ PASS: gh CLI found at", stdout.strip())
        tests_passed += 1
    else:
        print("  ❌ FAIL: gh CLI not found")

    # Test 2: gh authentication
    tests_total += 1
    print("\nTest 2: GitHub authentication...")
    stdout, stderr, code = run_command("gh auth status")
    if code == 0 and "Logged in" in stdout:
        print("  ✅ PASS: Authenticated to GitHub")
        tests_passed += 1
    else:
        print("  ❌ FAIL: Not authenticated")
        print(f"  Output: {stdout}")

    # Test 3: Team Bus access
    tests_total += 1
    print(f"\nTest 3: Team Bus Issue #{TEAM_BUS_ISSUE} access...")
    cmd = f'gh issue view {TEAM_BUS_ISSUE} -R {TEAM_BUS_REPO} --json title'
    stdout, stderr, code = run_command(cmd)
    if code == 0:
        title_data = json.loads(stdout)
        print(f"  ✅ PASS: Can read issue - '{title_data.get('title', 'N/A')}'")
        tests_passed += 1
    else:
        print(f"  ❌ FAIL: Cannot access issue")
        print(f"  Error: {stderr}")

    # Test 4: Local bus file
    tests_total += 1
    print(f"\nTest 4: Local bus file at {LOCAL_BUS_FILE}...")
    if LOCAL_BUS_FILE.exists():
        line_count = len(LOCAL_BUS_FILE.read_text().splitlines())
        print(f"  ✅ PASS: Local bus exists ({line_count} messages)")
        tests_passed += 1
    else:
        print(f"  ⚠️  WARN: Local bus file not found (not critical)")

    # Test 5: Write permissions
    tests_total += 1
    print(f"\nTest 5: Write permissions for state file...")
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps({"test": True}))
        print(f"  ✅ PASS: Can write to {STATE_FILE}")
        tests_passed += 1
    except Exception as e:
        print(f"  ❌ FAIL: Cannot write state file: {e}")

    # Test 6: Actual read functionality
    tests_total += 1
    print(f"\nTest 6: Functional test - Read last comment...")
    cmd = f'gh issue view {TEAM_BUS_ISSUE} -R {TEAM_BUS_REPO} --json comments | jq -r \'.comments[-1] | .author.login\''
    stdout, stderr, code = run_command(cmd)
    if code == 0 and stdout.strip():
        print(f"  ✅ PASS: Last comment by: {stdout.strip()}")
        tests_passed += 1
    else:
        print(f"  ❌ FAIL: Cannot read comments")

    # Calculate NNP score
    nnp_score = tests_passed / tests_total if tests_total > 0 else 0.0

    print("\n" + "="*60)
    print(f"VERIFICATION RESULTS")
    print("="*60)
    print(f"Tests Passed: {tests_passed}/{tests_total} ({nnp_score*100:.1f}%)")
    print(f"NNP Score: {nnp_score:.2f}")

    if nnp_score >= 0.70:
        verdict = "✅ KEEP - System functional and reliable"
    elif nnp_score >= 0.40:
        verdict = "⚠️  INTEGRATE - Some issues, needs fixes"
    else:
        verdict = "❌ OMIT - System not functional, major issues"

    print(f"Verdict: {verdict}")
    print("="*60)

    return nnp_score >= 0.70


def main():
    """Main entry point"""

    if len(sys.argv) > 1:
        if sys.argv[1] == "--verify":
            success = verify_functionality()
            sys.exit(0 if success else 1)
        else:
            # Post message
            message = " ".join(sys.argv[1:])
            success = post_to_team_bus(message)
            sys.exit(0 if success else 1)
    else:
        # Just read
        success = read_team_bus()
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
