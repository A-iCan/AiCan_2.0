#!/usr/bin/env python3
"""
Trinity Execution Monitor Agent
Tracks CD execution of Trinity bootstrap script and orchestrator restart
Runs autonomous checks every 30 seconds for 5 minutes
"""

import json
import time
import os
from pathlib import Path
from datetime import datetime
import glob

class TrinityExecutionMonitor:
    def __init__(self):
        self.home = Path.home()
        self.devage = self.home / "DevAge"
        self.s23g = self.devage / "s23g"
        self.coordination_dir = self.s23g / "coordination"
        self.bin_dir = self.home / "bin"
        self.log_file = self.s23g / "logs" / "cc_30h_orchestrator.log"
        self.current_orchestrator_pid = 68514
        self.check_count = 0
        self.max_checks = 10
        self.interval_seconds = 30

    def check_trinity_wrappers(self):
        """Check if Trinity wrapper scripts were created"""
        wrappers = {
            "p1_wrapper": self.bin_dir / "p1_wrapper.sh",
            "p2_wrapper": self.bin_dir / "p2_wrapper.sh",
            "p3_wrapper": self.bin_dir / "p3_wrapper.sh"
        }

        results = {}
        for name, path in wrappers.items():
            results[name] = {
                "exists": path.exists(),
                "path": str(path),
                "created": self._get_file_timestamp(path) if path.exists() else None
            }

        return results

    def check_trinity_socket(self):
        """Check if Trinity tmux socket was created"""
        socket_path = self.home / ".tmux" / "aican_trinity.sock"

        return {
            "exists": socket_path.exists(),
            "path": str(socket_path),
            "created": self._get_file_timestamp(socket_path) if socket_path.exists() else None
        }

    def check_orchestrator_restart(self):
        """Check if orchestrator was restarted (new PID)"""
        if not self.log_file.exists():
            return {"status": "LOG_NOT_FOUND", "new_pid": None}

        # Read last 50 lines for latest PID
        with open(self.log_file, 'r') as f:
            lines = f.readlines()
            last_lines = lines[-50:] if len(lines) > 50 else lines

        # Look for PID in log lines (format: "Orchestrator started (PID: XXXXX)")
        new_pid = None
        for line in reversed(last_lines):
            if "PID:" in line or "started" in line.lower():
                # Extract PID from line
                parts = line.split()
                for i, part in enumerate(parts):
                    if part.isdigit() and len(part) >= 4:
                        new_pid = int(part)
                        break
                if new_pid:
                    break

        restarted = new_pid is not None and new_pid != self.current_orchestrator_pid

        return {
            "status": "RESTARTED" if restarted else "SAME_PID",
            "old_pid": self.current_orchestrator_pid,
            "new_pid": new_pid,
            "log_path": str(self.log_file)
        }

    def check_cd_coordination_files(self):
        """Check for new CD coordination files"""
        cd_files = list(self.coordination_dir.glob("CD_TO_CC_*.json"))
        cd_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)

        results = {
            "total_count": len(cd_files),
            "latest_files": []
        }

        # Get 3 most recent files
        for f in cd_files[:3]:
            with open(f, 'r') as file:
                try:
                    data = json.load(file)
                    results["latest_files"].append({
                        "file": f.name,
                        "timestamp": data.get("timestamp"),
                        "type": data.get("type"),
                        "action": data.get("action"),
                        "modified": self._get_file_timestamp(f)
                    })
                except:
                    pass

        return results

    def _get_file_timestamp(self, path):
        """Get file modification timestamp"""
        if not path.exists():
            return None
        return datetime.fromtimestamp(path.stat().st_mtime).isoformat()

    def calculate_completion_estimate(self, status):
        """Estimate time to completion based on current status"""
        trinity_complete = all(w["exists"] for w in status["trinity_wrappers"].values())
        orchestrator_restarted = status["orchestrator_restart"]["status"] == "RESTARTED"

        if trinity_complete and orchestrator_restarted:
            return "COMPLETE - All tasks finished"

        pending_tasks = []
        if not trinity_complete:
            pending_tasks.append("Trinity wrapper creation")
        if not orchestrator_restarted:
            pending_tasks.append("Orchestrator restart")

        # Estimate: If CD is active, should complete in 1-3 minutes
        return f"PENDING - Awaiting: {', '.join(pending_tasks)} (Est. 1-3 min)"

    def run_check(self):
        """Run single monitoring check"""
        self.check_count += 1

        status = {
            "check_number": self.check_count,
            "timestamp": datetime.now().isoformat(),
            "trinity_wrappers": self.check_trinity_wrappers(),
            "trinity_socket": self.check_trinity_socket(),
            "orchestrator_restart": self.check_orchestrator_restart(),
            "cd_coordination": self.check_cd_coordination_files()
        }

        status["completion_estimate"] = self.calculate_completion_estimate(status)

        # Write status to coordination file
        status_file = self.coordination_dir / f"CC_MONITOR_STATUS_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(status_file, 'w') as f:
            json.dump(status, f, indent=2)

        return status

    def print_status_report(self, status):
        """Print human-readable status report"""
        print(f"\n{'='*80}")
        print(f"TRINITY EXECUTION MONITOR - Check {status['check_number']}/{self.max_checks}")
        print(f"Timestamp: {status['timestamp']}")
        print(f"{'='*80}\n")

        # Trinity Wrappers
        print("📂 TRINITY WRAPPERS:")
        for name, info in status["trinity_wrappers"].items():
            symbol = "✅" if info["exists"] else "❌"
            print(f"  {symbol} {name}: {info['path']}")
            if info["created"]:
                print(f"     Created: {info['created']}")

        # Trinity Socket
        print("\n🔌 TRINITY SOCKET:")
        socket = status["trinity_socket"]
        symbol = "✅" if socket["exists"] else "❌"
        print(f"  {symbol} {socket['path']}")
        if socket["created"]:
            print(f"     Created: {socket['created']}")

        # Orchestrator Restart
        print("\n🔄 ORCHESTRATOR RESTART:")
        orch = status["orchestrator_restart"]
        if orch["status"] == "RESTARTED":
            print(f"  ✅ RESTARTED: PID {orch['old_pid']} → {orch['new_pid']}")
        else:
            print(f"  ⏳ PENDING: Current PID {orch['old_pid']}")

        # CD Coordination
        print("\n📨 CD COORDINATION FILES:")
        cd = status["cd_coordination"]
        print(f"  Total: {cd['total_count']} files")
        if cd["latest_files"]:
            print("  Latest 3 files:")
            for f in cd["latest_files"]:
                print(f"    • {f['file']} ({f['type']}) - {f['modified']}")

        # Completion Estimate
        print(f"\n⏱️  COMPLETION ESTIMATE:")
        print(f"  {status['completion_estimate']}")
        print(f"\n{'='*80}\n")

    def run_monitoring_cycle(self):
        """Run full monitoring cycle (10 checks over 5 minutes)"""
        print("🚀 Starting Trinity Execution Monitoring Agent")
        print(f"   Interval: {self.interval_seconds}s | Duration: {self.max_checks} checks\n")

        while self.check_count < self.max_checks:
            status = self.run_check()
            self.print_status_report(status)

            # Check if complete
            if "COMPLETE" in status["completion_estimate"]:
                print("✅ ALL TASKS COMPLETE - Monitoring finished early")
                break

            # Wait for next check
            if self.check_count < self.max_checks:
                print(f"⏳ Waiting {self.interval_seconds}s until next check...")
                time.sleep(self.interval_seconds)

        print("\n🏁 Monitoring cycle complete")

if __name__ == "__main__":
    monitor = TrinityExecutionMonitor()
    monitor.run_monitoring_cycle()
