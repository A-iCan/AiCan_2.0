#!/usr/bin/env python3
"""
CLAUDE.md Compliance Validator
Checks actions against CLAUDE.md protocols before execution
"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

class ClaudeMdValidator:
    def __init__(self, claude_md_path="~/DevAge/CLAUDE.md"):
        self.claude_md_path = Path(claude_md_path).expanduser()
        self.protocols = self._load_protocols()

    def _load_protocols(self):
        """Load key protocols from CLAUDE.md"""
        return {
            "mode_1_active": self._detect_mode_1(),
            "compact_output_required": True,
            "task_tool_blocks_interface": True,
            "auto_prompt_required": ["operational", "system", "architectural"],
            "real_time_latency_target": 60  # seconds
        }

    def _detect_mode_1(self):
        """Detect if user is actively monitoring (Mode 1)"""
        # Check for recent user messages in coordination files
        coord_dir = Path("~/DevAge/s23g/coordination").expanduser()
        if not coord_dir.exists():
            return False

        # Look for recent CC files (last 15 minutes = Mode 1)
        now = datetime.now(timezone.utc).timestamp()
        fifteen_min_ago = now - (15 * 60)

        recent_files = [
            f for f in coord_dir.glob("CC_*.json")
            if f.stat().st_mtime > fifteen_min_ago
        ]

        return len(recent_files) > 0  # Active if recent coordination

    def validate_action(self, action_type, details=None):
        """
        Validate action against CLAUDE.md protocols

        Args:
            action_type: "task_tool", "bash", "claude_md_update", "sop_deviation"
            details: Additional context

        Returns:
            dict with "allowed", "reason", "alternatives"
        """
        mode_1 = self.protocols["mode_1_active"]

        if action_type == "task_tool":
            if mode_1:
                return {
                    "allowed": False,
                    "reason": "Mode 1 active - Task tool blocks interface (violates real-time priority)",
                    "alternatives": ["Write coordination file", "Delegate to CD", "File-based agent coordination"]
                }
            return {"allowed": True, "reason": "Mode 2 or Mode 1 exception approved"}

        elif action_type == "bash":
            return {
                "allowed": False,
                "reason": "Bash in P1 requires user input (breaks autonomous operation)",
                "alternatives": ["Delegate to CD for P2 execution", "Use Read/Write tools"]
            }

        elif action_type == "claude_md_update":
            change_type = details.get("change_type", "unknown") if details else "unknown"
            if change_type in self.protocols["auto_prompt_required"]:
                return {
                    "allowed": False,
                    "reason": f"CLAUDE.md {change_type} change requires user approval (auto-prompt protocol)",
                    "alternatives": ["Create approval request coordination file first"]
                }
            return {"allowed": True, "reason": "Non-operational change"}

        elif action_type == "sop_deviation":
            return {
                "allowed": False,
                "reason": "SOP deviation requires user approval per CLAUDE.md",
                "alternatives": ["Request approval via coordination file", "Maintain current SOP"]
            }

        return {"allowed": True, "reason": "No protocol violation detected"}

    def get_mode_1_checklist(self):
        """Return Mode 1 compliance checklist"""
        return {
            "stay_responsive": "Use Write/Read tools (non-blocking)",
            "avoid_task_tool": "Minimal usage - blocks interface",
            "compact_output": "Single-line status updates",
            "quick_acks": "Respond to user within 60s",
            "cd_research_mode": "Should be OFF in D1"
        }

    def generate_violation_alert(self, action_type, validation_result):
        """Generate violation alert for user"""
        alert = {
            "schema": "v2",
            "type": "PROTOCOL_VIOLATION_ALERT",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action_attempted": action_type,
            "allowed": validation_result["allowed"],
            "reason": validation_result["reason"],
            "alternatives": validation_result.get("alternatives", [])
        }

        # Write to coordination directory
        coord_dir = Path("~/DevAge/s23g/coordination").expanduser()
        coord_dir.mkdir(parents=True, exist_ok=True)

        filename = f"CC_PROTOCOL_VIOLATION_ALERT_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}.json"
        filepath = coord_dir / filename

        with open(filepath, 'w') as f:
            json.dump(alert, f, indent=2)

        return filepath

# Quick validation function for CC to use
def validate_before_action(action_type, details=None):
    """Quick validation - returns True if allowed, False if violation"""
    validator = ClaudeMdValidator()
    result = validator.validate_action(action_type, details)

    if not result["allowed"]:
        # Generate alert
        validator.generate_violation_alert(action_type, result)
        print(f"❌ CLAUDE.md Protocol Violation: {result['reason']}")
        if result.get("alternatives"):
            print(f"✅ Alternatives: {', '.join(result['alternatives'])}")
        return False

    return True

if __name__ == "__main__":
    import sys

    # CLI mode for hooks
    if len(sys.argv) > 1:
        validator = ClaudeMdValidator()
        command = sys.argv[1]

        if command == "check_mode":
            # Return MODE_1 or MODE_2 for hook to check
            mode = "MODE_1" if validator.protocols["mode_1_active"] else "MODE_2"
            print(mode)
            sys.exit(0)

        elif command == "check_approval":
            # Check if action needs approval
            action_type = sys.argv[2] if len(sys.argv) > 2 else "unknown"
            change_type = sys.argv[3] if len(sys.argv) > 3 else "operational"

            result = validator.validate_action(action_type, {"change_type": change_type})
            status = "BLOCKED" if not result["allowed"] else "ALLOWED"
            print(status)
            sys.exit(0 if result["allowed"] else 1)

        else:
            print(f"Unknown command: {command}")
            sys.exit(1)

    # Self-test mode (no CLI args)
    validator = ClaudeMdValidator()

    print("🧪 Testing CLAUDE.md Validator\n")

    # Test Task tool in Mode 1
    print("Test 1: Task tool when Mode 1 active")
    result = validator.validate_action("task_tool")
    print(f"  Allowed: {result['allowed']}")
    print(f"  Reason: {result['reason']}\n")

    # Test CLAUDE.md update
    print("Test 2: CLAUDE.md operational change")
    result = validator.validate_action("claude_md_update", {"change_type": "operational"})
    print(f"  Allowed: {result['allowed']}")
    print(f"  Reason: {result['reason']}\n")

    # Test Bash
    print("Test 3: Bash command in P1")
    result = validator.validate_action("bash")
    print(f"  Allowed: {result['allowed']}")
    print(f"  Reason: {result['reason']}\n")

    # Mode 1 checklist
    print("Mode 1 Compliance Checklist:")
    for key, value in validator.get_mode_1_checklist().items():
        print(f"  ✅ {key}: {value}")
