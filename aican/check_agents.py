#!/usr/bin/env python3
"""Check status of running agents"""

import asyncio
import sys
import os

sys.path.insert(0, os.getcwd())

from aican.mlops.agent_deployer import MLOpsAgentDeployer


async def check_status():
    deployer = MLOpsAgentDeployer("aican-production", enable_metrics=False)

    print("=" * 60)
    print("AICAN AGENT STATUS")
    print("=" * 60)
    print()

    # This would need to connect to actual running instance
    # For now, show structure
    print("📊 To monitor agents:")
    print("   1. Ensure agents are deployed")
    print("   2. Check Prometheus metrics at http://localhost:9090")
    print("   3. View Grafana dashboards at http://localhost:3000")
    print()
    print("🚀 Quick commands:")
    print("   Start: bash aican/start_agents.sh")
    print("   Deploy: python3 aican/deploy_production_agents.py")
    print()


if __name__ == "__main__":
    asyncio.run(check_status())
