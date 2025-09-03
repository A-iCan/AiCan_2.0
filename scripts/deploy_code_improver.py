#!/usr/bin/env python3
"""
Deploy Autonomous Code Improver
Starts the continuous code quality improvement system
"""

import asyncio
import logging
import sys
import signal
from pathlib import Path
import argparse
import json
from datetime import datetime

# Add project to path
sys.path.append(str(Path(__file__).parent))

from aican.agents.tu_agent_supervisor import create_tu_agent_supervisor
from aican.agents.autonomous_code_improver import AutonomousCodeImprover

# Global references for signal handling
tu_agent = None
code_improver = None
monitoring_task = None


async def signal_handler(sig, frame):
    """Handle shutdown signals"""
    print("\n🛑 Shutting down Autonomous Code Improver...")

    if code_improver:
        status = await code_improver.stop()
        print(f"Final statistics: {json.dumps(status, indent=2)}")

    if tu_agent and hasattr(tu_agent, "shutdown"):
        await tu_agent.shutdown()

    sys.exit(0)


async def deploy_code_improver(paths: list, scan_interval: int = 300):
    """Deploy the autonomous code improvement system"""
    global tu_agent, code_improver, monitoring_task

    print("🚀 Deploying Autonomous Code Improvement System")
    print("=" * 70)

    try:
        # Initialize Tu Agent
        print("\n1️⃣ Initializing Tu Agent Supervisor...")
        tu_agent = create_tu_agent_supervisor()
        await tu_agent.initialize()
        print("   ✅ Tu Agent initialized with full system access")

        # Create Code Improver
        print("\n2️⃣ Creating Autonomous Code Improver...")
        code_improver = AutonomousCodeImprover(tu_agent)
        code_improver.scan_interval = scan_interval
        print("   ✅ Code Improver created")

        # Start monitoring
        print(f"\n3️⃣ Starting code monitoring for paths: {paths}")
        result = await code_improver.start(paths)
        print(f"   ✅ Monitoring started: {result}")

        # Display initial status
        print("\n4️⃣ Initial System Status:")
        status = code_improver.get_status()
        print(f"   📊 Monitored paths: {status['monitored_paths']}")
        print(f"   ⏱️ Scan interval: {scan_interval} seconds")
        print(f"   🎯 Quality threshold: {code_improver.min_quality_threshold}")

        # Setup monitoring dashboard
        print("\n5️⃣ Starting monitoring dashboard...")
        monitoring_task = asyncio.create_task(monitor_improvements(code_improver))

        print("\n✅ Autonomous Code Improvement System deployed successfully!")
        print("\n📝 System Features:")
        print("   • Continuous code quality monitoring")
        print("   • Automatic improvement suggestions")
        print("   • Tu Agent approval workflow")
        print("   • SOLID principles evaluation")
        print("   • Security vulnerability detection")
        print("   • Performance optimization")
        print("   • Documentation improvement")
        print("   • Automated refactoring")

        print("\n🤖 Tu Agent Chain of Command:")
        print("   Claude Code → Tu Agent → Code Improvements")

        print("\n⚡ System is now running. Press Ctrl+C to stop.")

        # Keep running
        while True:
            await asyncio.sleep(60)

            # Print periodic status
            status = code_improver.get_status()
            quality_summary = status.get("code_quality_summary", {})

            print(f"\n📊 Status Update ({datetime.now().strftime('%H:%M:%S')}):")
            print(f"   Files analyzed: {status['statistics']['files_analyzed']}")
            print(
                f"   Improvements suggested: {status['statistics']['improvements_suggested']}"
            )
            print(
                f"   Improvements applied: {status['statistics']['improvements_applied']}"
            )

            if quality_summary.get("total_files", 0) > 0:
                print(
                    f"   Average quality score: {quality_summary.get('average_quality_score', 0):.2f}"
                )
                print(
                    f"   Files needing improvement: {quality_summary.get('files_needing_improvement', 0)}"
                )

    except KeyboardInterrupt:
        await signal_handler(None, None)
    except Exception as e:
        print(f"\n❌ Deployment error: {e}")
        logging.error(f"Deployment failed: {e}", exc_info=True)
        sys.exit(1)


async def monitor_improvements(code_improver: AutonomousCodeImprover):
    """Monitor and report on improvements"""

    while True:
        try:
            await asyncio.sleep(600)  # Report every 10 minutes

            status = code_improver.get_status()
            stats = status["statistics"]

            if stats["improvements_applied"] > 0:
                print(f"\n🎉 Improvement Report:")
                print(f"   Total improvements applied: {stats['improvements_applied']}")
                print(
                    f"   Quality score improvements: +{stats['quality_score_improvements']:.2f}"
                )
                print(f"   Security issues fixed: {stats['security_issues_fixed']}")
                print(
                    f"   Performance optimizations: {stats['performance_optimizations']}"
                )

                # Show recent improvements
                recent = status.get("recent_improvements", [])
                if recent:
                    print("\n   Recent improvements:")
                    for imp in recent[-3:]:
                        print(
                            f"     • {imp['file_path']}: {imp['improvement_type']} "
                            f"(+{imp['target_score'] - imp['original_score']:.2f})"
                        )

        except Exception as e:
            logging.error(f"Monitoring error: {e}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Deploy Autonomous Code Improver")
    parser.add_argument(
        "paths", nargs="+", help="Paths to monitor (files or directories)"
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=300,
        help="Scan interval in seconds (default: 300)",
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level",
    )

    args = parser.parse_args()

    # Setup logging
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    # Handle signals
    signal.signal(signal.SIGINT, lambda s, f: asyncio.create_task(signal_handler(s, f)))
    signal.signal(
        signal.SIGTERM, lambda s, f: asyncio.create_task(signal_handler(s, f))
    )

    # Run deployment
    asyncio.run(deploy_code_improver(args.paths, args.interval))


if __name__ == "__main__":
    main()
