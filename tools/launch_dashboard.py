#!/usr/bin/env python3
"""
AiCan Dashboard Launcher
Simplified launcher for the agent activity dashboard
"""

import os
import subprocess
import sys
from pathlib import Path


def install_requirements():
    """Install required packages"""
    required_packages = ["streamlit", "plotly", "pandas", "numpy"]

    print("📦 Installing required packages...")
    for package in required_packages:
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", package, "--quiet"]
            )
            print(f"✅ {package} installed")
        except subprocess.CalledProcessError:
            print(f"⚠️  Failed to install {package}")


def launch_dashboard():
    """Launch the Streamlit dashboard"""
    dashboard_path = Path(__file__).parent / "agent_dashboard_app.py"

    print("\n🚀 Launching AiCan Agent Dashboard...")
    print("📱 Dashboard will open in your default browser")
    print("🔗 URL: http://localhost:8501")
    print("⏹️  Press Ctrl+C to stop the dashboard")
    print("-" * 50)

    # Launch Streamlit
    try:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                str(dashboard_path),
                "--server.port=8501",
                "--server.address=localhost",
                "--browser.gatherUsageStats=false",
            ]
        )
    except KeyboardInterrupt:
        print("\n\n⏹️  Dashboard stopped by user")
    except Exception as e:
        print(f"❌ Error launching dashboard: {e}")


if __name__ == "__main__":
    print("🤖 AiCan Agent Dashboard Launcher")
    print("=" * 40)

    # Install requirements
    install_requirements()

    # Launch dashboard
    launch_dashboard()
