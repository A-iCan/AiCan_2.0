#!/usr/bin/env python3
"""
Launch 30-Hour Agent Monitoring System
Starts both monitoring daemon and dashboard server
"""

import subprocess
import sys
import time
from pathlib import Path
import signal


class MonitoringSystemLauncher:
    """Launches and manages monitoring system components"""

    def __init__(self):
        self.base_path = Path(__file__).parent
        self.daemon_script = self.base_path / "agent_monitor_30h.py"
        self.dashboard_script = self.base_path / "dashboard_server.py"
        self.processes = []

    def start_daemon(self):
        """Start monitoring daemon in background"""
        print("🚀 Starting monitoring daemon...")

        proc = subprocess.Popen(
            [sys.executable, str(self.daemon_script)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )

        self.processes.append(("daemon", proc))
        print(f"   ✅ Daemon started (PID: {proc.pid})")

        return proc

    def start_dashboard(self):
        """Start dashboard server"""
        print("🌐 Starting dashboard server...")

        proc = subprocess.Popen(
            [sys.executable, str(self.dashboard_script)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )

        self.processes.append(("dashboard", proc))
        print(f"   ✅ Dashboard started (PID: {proc.pid})")
        print(f"   📊 Access at: http://localhost:3000/agent-monitor")

        return proc

    def monitor_processes(self):
        """Monitor both processes and restart if needed"""
        print("\n📡 Monitoring system components...")
        print("   Press Ctrl+C to stop all components\n")

        try:
            while True:
                for name, proc in self.processes:
                    if proc.poll() is not None:
                        print(f"⚠️  {name} process died! Restarting...")

                        if name == "daemon":
                            new_proc = self.start_daemon()
                        else:
                            new_proc = self.start_dashboard()

                        # Replace in list
                        self.processes = [(n, p if n != name else new_proc) for n, p in self.processes]

                time.sleep(5)

        except KeyboardInterrupt:
            print("\n\n🛑 Shutting down monitoring system...")
            self.shutdown()

    def shutdown(self):
        """Gracefully shut down all processes"""
        for name, proc in self.processes:
            if proc.poll() is None:
                print(f"   Stopping {name} (PID: {proc.pid})...")
                proc.terminate()

                try:
                    proc.wait(timeout=5)
                    print(f"   ✅ {name} stopped")
                except subprocess.TimeoutExpired:
                    print(f"   ⚠️  Force killing {name}...")
                    proc.kill()

        print("\n✅ All monitoring components stopped")

    def run(self):
        """Main entry point"""
        print("=" * 60)
        print("AiCan 30-Hour Agent Monitoring System")
        print("=" * 60)
        print()

        # Verify scripts exist
        if not self.daemon_script.exists():
            print(f"❌ Daemon script not found: {self.daemon_script}")
            return 1

        if not self.dashboard_script.exists():
            print(f"❌ Dashboard script not found: {self.dashboard_script}")
            return 1

        # Start components
        daemon_proc = self.start_daemon()
        time.sleep(2)  # Give daemon time to initialize

        dashboard_proc = self.start_dashboard()
        time.sleep(2)  # Give dashboard time to start

        # Monitor and keep alive
        self.monitor_processes()

        return 0


def main():
    launcher = MonitoringSystemLauncher()
    sys.exit(launcher.run())


if __name__ == "__main__":
    main()
