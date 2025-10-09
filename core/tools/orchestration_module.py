#!/usr/bin/env python3
"""
CD Orchestration Module - P1 Claude CLI Integration
Simple Python module for safe command dispatch in terminal environment.
Replaces complex SDK/MCP approach with practical subprocess wrappers.

Architecture: Direct Python imports (not decorators), callable from CD scripts.
"""
import subprocess
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any


class OrchestrationModule:
    """
    Safe orchestration interface for CD to execute commands in P1.
    Provides dispatch, monitoring, and health check functionality.
    """

    def __init__(self, coord_dir: Optional[Path] = None):
        """
        Initialize orchestration module.

        Args:
            coord_dir: Path to coordination directory (default: ~/DevAge/s23g/coordination)
        """
        self.coord_dir = coord_dir or Path.home() / "DevAge/s23g/coordination"
        self.coord_dir.mkdir(parents=True, exist_ok=True)

    def dispatch(self, cmd: str, timeout: int = 30) -> Dict[str, Any]:
        """
        Safe command dispatch with timeout and error handling.

        Args:
            cmd: Shell command to execute
            timeout: Timeout in seconds (default: 30)

        Returns:
            Dict with status, stdout, stderr, and execution metadata
        """
        try:
            result = subprocess.run(
                cmd,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout
            )

            return {
                "status": "success" if result.returncode == 0 else "error",
                "returncode": result.returncode,
                "stdout": result.stdout.strip(),
                "stderr": result.stderr.strip(),
                "command": cmd,
                "timestamp": datetime.now(timezone.utc).isoformat() + "Z"
            }

        except subprocess.TimeoutExpired:
            return {
                "status": "timeout",
                "returncode": -1,
                "stdout": "",
                "stderr": f"Command exceeded {timeout} seconds",
                "command": cmd,
                "timestamp": datetime.now(timezone.utc).isoformat() + "Z"
            }

        except Exception as e:
            return {
                "status": "error",
                "returncode": -1,
                "stdout": "",
                "stderr": str(e),
                "command": cmd,
                "timestamp": datetime.now(timezone.utc).isoformat() + "Z"
            }

    def monitor_coordination(self) -> Dict[str, Any]:
        """
        Check coordination directory for pending requests and responses.

        Returns:
            Dict with pending/processed counts and recent file lists
        """
        if not self.coord_dir.exists():
            return {
                "status": "error",
                "error": "Coordination directory not found",
                "directory": str(self.coord_dir)
            }

        pending_requests = list(self.coord_dir.glob("CC_TO_CD_*.json"))
        processed_responses = list(self.coord_dir.glob("CD_TO_CC_RESPONSE_*.json"))

        # Sort by modification time (most recent first)
        pending_requests.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        processed_responses.sort(key=lambda x: x.stat().st_mtime, reverse=True)

        return {
            "status": "success",
            "pending_count": len(pending_requests),
            "processed_count": len(processed_responses),
            "pending_files": [f.name for f in pending_requests[:10]],
            "recent_responses": [f.name for f in processed_responses[:10]],
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z"
        }

    def check_agent_health(self) -> Dict[str, Any]:
        """
        Verify orchestration agent health (Safe Bridge, CD Monitor).

        Returns:
            Dict with agent status, PIDs, and health metrics
        """
        # Check CC Safe Bridge
        bridge_result = subprocess.run(
            "ps aux | grep cc_safe_bridge | grep -v grep",
            shell=True,
            capture_output=True,
            text=True
        )

        # Check CD Monitor
        cd_result = subprocess.run(
            "ps aux | grep cd_dispatch_tool | grep -v grep",
            shell=True,
            capture_output=True,
            text=True
        )

        bridge_running = bool(bridge_result.stdout.strip())
        cd_running = bool(cd_result.stdout.strip())

        # Extract PIDs if running
        bridge_pid = None
        if bridge_running:
            try:
                bridge_pid = int(bridge_result.stdout.split()[1])
            except (IndexError, ValueError):
                pass

        cd_pid = None
        if cd_running:
            try:
                cd_pid = int(cd_result.stdout.split()[1])
            except (IndexError, ValueError):
                pass

        return {
            "status": "success",
            "agents": {
                "cc_safe_bridge": {
                    "running": bridge_running,
                    "pid": bridge_pid,
                    "status": "running" if bridge_running else "stopped"
                },
                "cd_monitor": {
                    "running": cd_running,
                    "pid": cd_pid,
                    "status": "running" if cd_running else "stopped"
                }
            },
            "overall_health": "healthy" if bridge_running else "degraded",
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z"
        }

    def read_request(self, request_file: str) -> Optional[Dict[str, Any]]:
        """
        Read coordination request file safely.

        Args:
            request_file: Name or path of request file

        Returns:
            Dict with request data or None if error
        """
        try:
            path = self.coord_dir / request_file if "/" not in request_file else Path(request_file)
            return json.loads(path.read_text())
        except Exception as e:
            return {"error": str(e), "file": str(path)}

    def write_response(self, request_id: str, result: Dict[str, Any]) -> str:
        """
        Write coordination response file safely.

        Args:
            request_id: ID of original request
            result: Result data to write

        Returns:
            Path to created response file
        """
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        response_file = self.coord_dir / f"CD_TO_CC_RESPONSE_{timestamp}.json"

        response_data = {
            "request_id": request_id,
            "result": result,
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
            "agent": "CD"
        }

        # Atomic write: tmp file + rename
        tmp_file = response_file.with_suffix(".tmp")
        tmp_file.write_text(json.dumps(response_data, indent=2))
        tmp_file.rename(response_file)

        return str(response_file)


# Convenience functions for direct imports
orchestrator = OrchestrationModule()

def dispatch(cmd: str, timeout: int = 30) -> Dict[str, Any]:
    """Dispatch command via orchestrator"""
    return orchestrator.dispatch(cmd, timeout)

def monitor_coordination() -> Dict[str, Any]:
    """Monitor coordination directory"""
    return orchestrator.monitor_coordination()

def check_agent_health() -> Dict[str, Any]:
    """Check agent health"""
    return orchestrator.check_agent_health()


if __name__ == "__main__":
    # Self-test
    print("=== Orchestration Module Self-Test ===\n")

    print("1. Testing dispatch (ls command):")
    result = dispatch("ls -la ~/DevAge/s23g/coordination | head -5")
    print(f"   Status: {result['status']}")
    print(f"   Output: {result['stdout'][:100]}...")

    print("\n2. Testing coordination monitoring:")
    result = monitor_coordination()
    print(f"   Status: {result['status']}")
    print(f"   Pending: {result.get('pending_count', 0)}")
    print(f"   Processed: {result.get('processed_count', 0)}")

    print("\n3. Testing agent health check:")
    result = check_agent_health()
    print(f"   Status: {result['status']}")
    print(f"   CC Bridge: {result['agents']['cc_safe_bridge']['status']}")
    print(f"   CD Monitor: {result['agents']['cd_monitor']['status']}")

    print("\n✅ Self-test complete")
