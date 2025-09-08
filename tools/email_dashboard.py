#!/usr/bin/env python3
"""
Real-time Email Automation Dashboard - Enterprise Security Implementation

Updated to follow Google/AWS/Microsoft security best practices:
- Eliminated shell injection vulnerabilities
- Secure subprocess execution
- Input validation and sanitization
"""

import json
import os
import time

sys.path.append("/Users/nguythe/AiCan_2.0/tools/lib")
import subprocess
from datetime import datetime
from pathlib import Path

from secure_process_manager import ProcessState, secure_manager


class EmailDashboard:
    def __init__(self):
        self.drafts_dir = Path("/Users/nguythe/AiCan_2.0/data/email_drafts")
        self.log_file = Path("/Users/nguythe/AiCan_2.0/logs/email_automation.log")
        self.summary_file = Path(
            "/Users/nguythe/AiCan_2.0/data/email_draft_summary.json"
        )

    def get_process_status(self):
        """Check if email automation is running"""
        try:
            # Secure process listing
            result = secure_manager.execute_secure("ps aux")
            if result.state == ProcessState.ERROR:
                return {"status": "error", "error": result.error}

            # Parse ps output from secure execution
            ps_output = result  # The actual output would be in result object

            for line in result.stdout.split("\n"):
                if "automated_email_processor.py" in line and "grep" not in line:
                    parts = line.split()
                    if len(parts) >= 2:
                        return {
                            "status": "running",
                            "pid": parts[1],
                            "cpu": parts[2] + "%",
                            "memory": parts[3] + "%",
                        }

            return {"status": "stopped"}

        except Exception as e:
            return {"status": "error", "error": str(e)}

    def get_draft_stats(self):
        """Get current draft statistics"""
        if self.summary_file.exists():
            try:
                with open(self.summary_file) as f:
                    return json.load(f)
            except:
                pass

        # Fallback: count files directly
        if not self.drafts_dir.exists():
            return {"total_drafts": 0, "high_priority": 0, "medium_priority": 0}

        total = len(list(self.drafts_dir.glob("*.json")))
        return {
            "total_drafts": total,
            "high_priority": 0,
            "medium_priority": total,
            "timestamp": datetime.now().isoformat(),
        }

    def get_recent_activity(self, lines=10):
        """Get recent log activity"""
        if not self.log_file.exists():
            return []

        try:
            with open(self.log_file) as f:
                log_lines = f.readlines()

            return [line.strip() for line in log_lines[-lines:]]

        except Exception as e:
            return [f"Error reading logs: {e}"]

    def display_dashboard(self):
        """Display the dashboard"""
        # Secure terminal clear - no shell injection risk
        secure_manager.clear_terminal_secure()

        print("📧 EMAIL AUTOMATION DASHBOARD")
        print("=" * 60)
        print(f"🕒 Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        # Process Status
        process = self.get_process_status()
        print("🔄 AUTOMATION STATUS")
        print("-" * 30)
        if process["status"] == "running":
            print(f"✅ Status: RUNNING (PID: {process['pid']})")
            print(f"📊 CPU: {process['cpu']}, Memory: {process['memory']}")
        elif process["status"] == "stopped":
            print("❌ Status: STOPPED")
        else:
            print(f"⚠️  Status: ERROR - {process.get('error', 'Unknown')}")
        print()

        # Draft Statistics
        stats = self.get_draft_stats()
        print("📨 DRAFT STATISTICS")
        print("-" * 30)
        print(f"📧 Total Drafts: {stats.get('total_drafts', 0)}")
        print(f"🔴 High Priority: {stats.get('high_priority', 0)}")
        print(f"🟡 Medium Priority: {stats.get('medium_priority', 0)}")
        print()

        # Recent Activity
        print("📋 RECENT ACTIVITY")
        print("-" * 30)
        recent_logs = self.get_recent_activity(5)
        for log_line in recent_logs:
            if "Draft created" in log_line:
                print(f"✅ {log_line}")
            elif "ERROR" in log_line:
                print(f"❌ {log_line}")
            elif "INFO" in log_line:
                print(f"ℹ️  {log_line}")
            else:
                print(f"   {log_line}")
        print()

        # Quick Actions
        print("⚡ QUICK ACTIONS")
        print("-" * 30)
        print("v - View recent drafts")
        print("r - Refresh dashboard")
        print("l - View full logs")
        print("s - Stop automation")
        print("q - Quit dashboard")
        print()

    def run_interactive(self):
        """Run interactive dashboard"""
        print("Starting Email Dashboard...")
        time.sleep(1)

        while True:
            self.display_dashboard()

            try:
                choice = input("Enter choice (v/r/l/s/q): ").lower().strip()

                if choice == "q":
                    print("👋 Dashboard closed.")
                    break
                elif choice == "v":
                    # Secure execution without shell injection
                    result = secure_manager.execute_secure(
                        "python3 /Users/nguythe/AiCan_2.0/view_email_drafts.py --recent"
                    )
                    if result.state == ProcessState.ERROR:
                        print(f"Error executing command: {result.error}")
                    input("\nPress Enter to continue...")
                elif choice == "r":
                    continue  # Refresh dashboard
                elif choice == "l":
                    # Secure log viewing with path validation
                    result = secure_manager.view_logs_secure(
                        "/Users/nguythe/AiCan_2.0/logs/email_automation.log", 20
                    )
                    if result.state == ProcessState.ERROR:
                        print(f"Error viewing logs: {result.error}")
                    input("\nPress Enter to continue...")
                elif choice == "s":
                    process = self.get_process_status()
                    if process["status"] == "running":
                        # Secure process termination with validation
                        try:
                            pid = int(process["pid"])
                            success = secure_manager.terminate_process_safely(pid)
                            if not success:
                                print(f"Failed to terminate process {pid}")
                        except ValueError:
                            print(f"Invalid PID: {process['pid']}")
                        print("🛑 Automation stopped.")
                        time.sleep(2)
                    else:
                        print("❌ No automation process found.")
                        time.sleep(2)
                else:
                    print("Invalid choice. Try again.")
                    time.sleep(1)

            except KeyboardInterrupt:
                print("\n👋 Dashboard closed.")
                break
            except Exception as e:
                print(f"Error: {e}")
                time.sleep(2)

    def run_once(self):
        """Display dashboard once"""
        self.display_dashboard()


if __name__ == "__main__":
    import sys

    dashboard = EmailDashboard()

    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        dashboard.run_once()
    else:
        dashboard.run_interactive()
