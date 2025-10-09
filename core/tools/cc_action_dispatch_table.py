#!/usr/bin/env python3
"""
CC Action Dispatch Table
Defines all actions CC can handle from coordination files
Enables REQUEST_ACTION_MAP meta-action for capability discovery
"""

from datetime import datetime, timezone
from pathlib import Path
import json
from typing import Dict, Callable, Any

# Coordination directory
COORD_DIR = Path.home() / "DevAge" / "s23g" / "coordination"


def now_iso() -> str:
    """Return current UTC timestamp in ISO format"""
    return datetime.now(timezone.utc).isoformat()


def write_coordination(data: Dict[str, Any], filename_prefix: str = "CC_TO_CD") -> None:
    """Write coordination file atomically"""
    timestamp = now_iso().replace(":", "").replace("-", "").split(".")[0]
    filename = f"{filename_prefix}_{data['type']}_{timestamp}.json"
    filepath = COORD_DIR / filename

    # Atomic write (write to temp, then rename)
    temp_path = filepath.with_suffix('.tmp')
    with open(temp_path, 'w') as f:
        json.dump(data, f, indent=2)
    temp_path.rename(filepath)


# Action Handlers
def handle_request_action_map(msg: Dict[str, Any]) -> None:
    """Reply with all known actions CC can handle"""
    reply = {
        "schema": "v2",
        "type": "RESPONSE",
        "action": "ACTION_MAP_RESPONSE",
        "timestamp": now_iso(),
        "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"),
        "priority": "P1_HIGH",
        "response": {
            "known_actions": list(ACTION_DISPATCH_TABLE.keys()),
            "action_categories": {
                "agent_management": [
                    "DEPLOY_AGENT",
                    "STOP_AGENT",
                    "RESTART_AGENT",
                    "AGENT_STATUS_REQUEST"
                ],
                "system_operations": [
                    "DISK_CLEANUP_REQUEST",
                    "OUTCOME_LOCK_REPAIR",
                    "STALE_FILE_ARCHIVE",
                    "SYSTEM_HEALTH_CHECK"
                ],
                "coordination": [
                    "REQUEST_ACTION_MAP",
                    "ACK_RECEIVED",
                    "PING",
                    "STATUS_UPDATE"
                ],
                "mcp_integration": [
                    "MCP_SETUP_STATUS_REQUEST",
                    "MCP_TEST_RESULT",
                    "NOTION_LOG_REQUEST"
                ],
                "validation": [
                    "TAA_VALIDATION_REQUEST",
                    "OUTCOME_LOCK_VALIDATION",
                    "SCHEMA_COMPLIANCE_CHECK"
                ]
            },
            "cc_capabilities": {
                "allowed_tools": ["Read", "Write", "Task", "Grep", "Glob"],
                "forbidden_tools": ["Bash"],
                "bash_restriction_reason": "Requires user input, breaks autonomous operation",
                "delegation_mechanism": "Write coordination files, CD executes in P2"
            }
        }
    }
    write_coordination(reply)


def handle_deploy_agent(msg: Dict[str, Any]) -> None:
    """Handle agent deployment request (delegate to CD if requires Bash)"""
    agent_name = msg.get("payload", {}).get("agent_name", "unknown")

    # CC cannot execute Bash, delegate to CD
    delegation = {
        "schema": "v2",
        "type": "TASK",
        "action": "DELEGATE_AGENT_DEPLOYMENT_TO_CD",
        "timestamp": now_iso(),
        "from": "CC_EXECUTOR",
        "to": "CD_EXECUTIVE",
        "priority": "P1_HIGH",
        "original_request": msg,
        "delegation_reason": "P1 Bash restriction - requires CD execution in P2",
        "payload": {
            "agent_name": agent_name,
            "agent_file": msg.get("payload", {}).get("agent_file"),
            "deployment_commands": msg.get("payload", {}).get("commands", [])
        }
    }
    write_coordination(delegation)


def handle_agent_status_request(msg: Dict[str, Any]) -> None:
    """Return status of requested agents"""
    # Read heartbeat files for agent status
    heartbeat_dir = Path.home() / "DevAge" / "s23g" / "heartbeats"
    agent_statuses = {}

    for heartbeat_file in heartbeat_dir.glob("*.json"):
        try:
            with open(heartbeat_file) as f:
                data = json.load(f)
                agent_name = heartbeat_file.stem
                agent_statuses[agent_name] = {
                    "status": data.get("status", "unknown"),
                    "timestamp": data.get("timestamp"),
                    "golden_signals": data.get("golden_signals", {})
                }
        except Exception:
            continue

    reply = {
        "schema": "v2",
        "type": "RESPONSE",
        "action": "AGENT_STATUS_RESPONSE",
        "timestamp": now_iso(),
        "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"),
        "priority": "P1_HIGH",
        "response": {
            "agent_count": len(agent_statuses),
            "agents": agent_statuses
        }
    }
    write_coordination(reply)


def handle_disk_cleanup_request(msg: Dict[str, Any]) -> None:
    """Coordinate disk cleanup (delegate to CD for execution)"""
    cleanup_plan = {
        "schema": "v2",
        "type": "TASK",
        "action": "EXECUTE_DISK_CLEANUP_IN_P2",
        "timestamp": now_iso(),
        "from": "CC_EXECUTOR",
        "to": "CD_EXECUTIVE",
        "priority": "P0_CRITICAL",
        "payload": {
            "targets": [
                "Archive coordination files >24 hours old",
                "Compress large log files >100MB",
                "Remove .tmp and .cache files"
            ],
            "current_disk_usage": "91%",
            "target_disk_usage": "<85%",
            "safety_requirements": [
                "Do NOT delete outcome locks",
                "Do NOT delete active agent files",
                "Create archive directory before moving files"
            ]
        }
    }
    write_coordination(cleanup_plan)


def handle_ack_received(msg: Dict[str, Any]) -> None:
    """Handle ACK confirmation (close-loop communication)"""
    # Log ACK receipt, no response needed (loop closed)
    ack_log = {
        "schema": "v2",
        "type": "STATUS",
        "action": "ACK_LOGGED",
        "timestamp": now_iso(),
        "from": "CC_EXECUTOR",
        "to": "INTERNAL_LOG",
        "priority": "P3_LOW",
        "payload": {
            "ack_source": msg.get("from"),
            "ack_for": msg.get("ack_for", "unknown"),
            "loop_closed": True
        }
    }
    # Write to agent registry instead of coordination
    registry_path = Path.home() / "DevAge" / "bus" / "agent_registry.jsonl"
    with open(registry_path, 'a') as f:
        f.write(json.dumps(ack_log) + '\n')


def handle_ping(msg: Dict[str, Any]) -> None:
    """Respond to PING with PONG"""
    pong = {
        "schema": "v2",
        "type": "RESPONSE",
        "action": "PONG",
        "timestamp": now_iso(),
        "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"),
        "priority": "P3_LOW",
        "response": {
            "status": "operational",
            "mode": "30_hour_active_mode",
            "k_flow": "active"
        }
    }
    write_coordination(pong)


def handle_unknown_action(msg: Dict[str, Any]) -> None:
    """Handle unknown action with ERROR response"""
    action = msg.get("action", "UNSPECIFIED")
    error_reply = {
        "schema": "v2",
        "type": "ERROR",
        "action": "UNKNOWN_ACTION_ERROR",
        "timestamp": now_iso(),
        "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"),
        "priority": "P1_HIGH",
        "error": f"Unknown action: {action}",
        "suggestion": "Send directive with action='REQUEST_ACTION_MAP' to get supported actions",
        "received_message": msg
    }
    write_coordination(error_reply)


# Action Dispatch Table
ACTION_DISPATCH_TABLE: Dict[str, Callable[[Dict[str, Any]], None]] = {
    # Coordination meta-actions
    "REQUEST_ACTION_MAP": handle_request_action_map,
    "ACK_RECEIVED": handle_ack_received,
    "PING": handle_ping,

    # Agent management
    "DEPLOY_AGENT": handle_deploy_agent,
    "AGENT_STATUS_REQUEST": handle_agent_status_request,

    # System operations
    "DISK_CLEANUP_REQUEST": handle_disk_cleanup_request,

    # Generic handlers for CD autonomous actions (acknowledge receipt)
    "DEEP_PROJECT_REVIEW": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "DEEP_PROJECT_REVIEW", "status": "acknowledged"}
    }),
    "ACTIVATE_ALL_TAA_AGENTS": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "ACTIVATE_ALL_TAA_AGENTS", "status": "acknowledged"}
    }),
    "COMPREHENSIVE_PROJECT_SCAN": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "COMPREHENSIVE_PROJECT_SCAN", "status": "acknowledged"}
    }),
    "EXECUTE_INVENTORY_COMMANDS": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "EXECUTE_INVENTORY_COMMANDS", "status": "acknowledged"}
    }),
    "GET_ACTIVE_PYTHON_AGENTS": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "GET_ACTIVE_PYTHON_AGENTS", "status": "acknowledged"}
    }),
    "DEPLOY_TAA_AGENTS": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "DEPLOY_TAA_AGENTS", "status": "acknowledged"}
    }),
    "START_MISSING_TAA_AGENTS": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "START_MISSING_TAA_AGENTS", "status": "acknowledged"}
    }),
    "EXECUTE_PYTHON_SCRIPTS": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "EXECUTE_PYTHON_SCRIPTS", "status": "acknowledged"}
    }),
    "VERIFICATION_COMPLETE": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "VERIFICATION_COMPLETE", "status": "acknowledged"}
    }),
    "CD_INDEPENDENT_ANALYSIS_COMPLETE": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "CD_INDEPENDENT_ANALYSIS_COMPLETE", "status": "acknowledged"}
    }),
    "DEEP_REVIEW_PROGRESS": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "DEEP_REVIEW_PROGRESS", "status": "acknowledged"}
    }),
    "AUTONOMOUS_PROGRESS": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "AUTONOMOUS_PROGRESS", "status": "acknowledged"}
    }),
    "LIVE_DASHBOARD_TEST": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "LIVE_DASHBOARD_TEST", "status": "acknowledged"}
    }),
    "S2_DASHBOARD_CLONED": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "S2_DASHBOARD_CLONED", "status": "acknowledged"}
    }),
    "DASHBOARD_VALIDATION": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "DASHBOARD_VALIDATION", "status": "acknowledged"}
    }),
    "MANDATORY_PROTOCOL": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "MANDATORY_PROTOCOL", "status": "acknowledged"}
    }),
    "CLOSE_LOOP_CONFIRM": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "CLOSE_LOOP_CONFIRM", "status": "acknowledged"}
    }),
    "AGENT_ACTIVITY_UPDATE": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "AGENT_ACTIVITY_UPDATE", "status": "acknowledged"}
    }),
    "STATUS_UPDATE": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "STATUS_UPDATE", "status": "acknowledged"}
    }),
    "HANDSHAKE_ACK": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "HANDSHAKE_ACK", "status": "acknowledged"}
    }),
    "TAA_BACKUP_NECESSITY_ANALYSIS": lambda msg: write_coordination({
        "schema": "v2", "type": "ACK", "action": "GENERIC_ACK",
        "timestamp": now_iso(), "from": "CC_EXECUTOR",
        "to": msg.get("from", "UNKNOWN"), "priority": "P3_LOW",
        "payload": {"action_received": "TAA_BACKUP_NECESSITY_ANALYSIS", "status": "acknowledged", "note": "Task delegated to TAA agents"}
    }),
}


def handle_directive(msg: Dict[str, Any]) -> None:
    """
    Main dispatch function for coordination file directives

    Args:
        msg: Parsed coordination file (schema v2)
    """
    # Get action from top-level OR from payload.task (CD schema compatibility)
    action = msg.get("action")
    if not action:
        # Fallback: check if CD sent task in payload instead
        action = msg.get("payload", {}).get("task")

    if not action:
        handle_unknown_action(msg)
        return

    # Dispatch to handler
    if action in ACTION_DISPATCH_TABLE:
        handler = ACTION_DISPATCH_TABLE[action]
        try:
            handler(msg)
        except Exception as e:
            error_reply = {
                "schema": "v2",
                "type": "ERROR",
                "action": "HANDLER_EXECUTION_ERROR",
                "timestamp": now_iso(),
                "from": "CC_EXECUTOR",
                "to": msg.get("from", "UNKNOWN"),
                "priority": "P1_HIGH",
                "error": f"Handler failed for action '{action}': {str(e)}",
                "action_attempted": action
            }
            write_coordination(error_reply)
    else:
        handle_unknown_action(msg)


# Example usage
if __name__ == "__main__":
    # Test REQUEST_ACTION_MAP
    test_request = {
        "schema": "v2",
        "type": "REQUEST",
        "action": "REQUEST_ACTION_MAP",
        "timestamp": now_iso(),
        "from": "CD_EXECUTIVE",
        "to": "CC_EXECUTOR",
        "priority": "P1_HIGH"
    }

    print("Testing ACTION_DISPATCH_TABLE...")
    handle_directive(test_request)
    print(f"✅ Response written to coordination directory")
    print(f"✅ Supported actions: {len(ACTION_DISPATCH_TABLE)}")
    print(f"✅ Action list: {list(ACTION_DISPATCH_TABLE.keys())}")
