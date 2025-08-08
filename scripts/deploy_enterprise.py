#!/usr/bin/env python3
"""
AiCan 2.0 Enterprise Deployment CLI
Command-line interface for deploying the complete enterprise system
"""

import asyncio
import argparse
import logging
import json
import sys
from pathlib import Path
from typing import Dict, Any

# Add project root to path
sys.path.append(str(Path(__file__).parent))

try:
    from aican.deployment.enterprise_deployer import deploy_enterprise_system, DEPLOYMENT_CONFIGS
except ImportError as e:
    print(f"Error importing deployment modules: {e}")
    print("Please ensure all dependencies are installed and the project structure is correct.")
    sys.exit(1)

def setup_logging(verbose: bool = False):
    """Setup logging configuration"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('deployment.log')
        ]
    )

def print_banner():
    """Print deployment banner"""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║                  🚀 AiCan 2.0 Enterprise                     ║
║              Comprehensive Deployment System                 ║
║                                                              ║
║  🔧 Memory Optimization    🛡️  Security Framework           ║
║  🔄 State Management       🎯 Orchestration                  ║
║  ⚡ Execution Engine       📊 Monitoring Dashboard          ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)

def print_deployment_modes():
    """Print available deployment modes"""
    print("\n📋 Available Deployment Modes:")
    print("=" * 50)
    
    for mode, config in DEPLOYMENT_CONFIGS.items():
        print(f"\n🎯 {mode.upper()}")
        print(f"   Target: {config.target_environment}")
        print(f"   Components: {len(config.components)}")
        print(f"   Memory Target: {config.infrastructure.get('target_memory_percent', 'N/A')}%")
        print(f"   Security: {'✅' if config.security_settings.get('auth_required') else '❌'}")
        print(f"   Auto-Scale: {'✅' if config.scaling_config.get('auto_scale') else '❌'}")

async def interactive_deployment():
    """Interactive deployment wizard"""
    print("\n🧙 Interactive Deployment Wizard")
    print("=" * 40)
    
    # Mode selection
    print("\nSelect deployment mode:")
    modes = list(DEPLOYMENT_CONFIGS.keys())
    for i, mode in enumerate(modes, 1):
        config = DEPLOYMENT_CONFIGS[mode]
        print(f"  {i}. {mode.title()} - {config.target_environment}")
    
    while True:
        try:
            choice = input(f"\nEnter choice (1-{len(modes)}): ").strip()
            mode_index = int(choice) - 1
            if 0 <= mode_index < len(modes):
                selected_mode = modes[mode_index]
                break
            else:
                print("❌ Invalid choice. Please try again.")
        except ValueError:
            print("❌ Please enter a valid number.")
    
    # Confirmation
    config = DEPLOYMENT_CONFIGS[selected_mode]
    print(f"\n📋 Deployment Summary:")
    print(f"   Mode: {selected_mode}")
    print(f"   Environment: {config.target_environment}")
    print(f"   Components: {', '.join(config.components)}")
    print(f"   Memory Target: {config.infrastructure.get('target_memory_percent')}%")
    
    confirm = input("\n🚀 Proceed with deployment? (y/N): ").strip().lower()
    if confirm not in ['y', 'yes']:
        print("❌ Deployment cancelled.")
        return None
    
    return selected_mode

async def run_deployment(mode: str, verbose: bool = False):
    """Run deployment with progress tracking"""
    print(f"\n🚀 Starting deployment in {mode} mode...")
    print("=" * 50)
    
    try:
        # Start deployment
        report = await deploy_enterprise_system(mode)
        
        # Display results
        print(f"\n{'='*60}")
        print(f"📊 DEPLOYMENT REPORT")
        print(f"{'='*60}")
        
        # Overall status
        status_emoji = "✅" if report['overall_status'] == 'success' else "⚠️" if report['overall_status'] == 'partial' else "❌"
        print(f"\n{status_emoji} Overall Status: {report['overall_status'].upper()}")
        print(f"⏱️  Duration: {report['duration_seconds']:.1f} seconds")
        print(f"📈 Success Rate: {report['success_rate']:.1%}")
        print(f"🔧 Total Components: {report['total_components']}")
        print(f"✅ Successful: {report['successful_deployments']}")
        print(f"❌ Failed: {report['failed_deployments']}")
        
        # Component details
        if verbose:
            print(f"\n📦 Component Details:")
            for result in report['results']:
                status_icon = "✅" if result['status'] == 'success' else "❌"
                print(f"   {status_icon} {result['component']}: {result['message']}")
        
        # System status
        print(f"\n💻 System Status:")
        sys_status = report['system_status']
        print(f"   Memory: {sys_status['memory_percent']:.1f}%")
        print(f"   CPU: {sys_status['cpu_percent']:.1f}%")
        print(f"   Disk: {sys_status['disk_percent']:.1f}%")
        
        # Next steps
        print(f"\n🎯 Next Steps:")
        if report['overall_status'] == 'success':
            print("   1. 📊 Access dashboard: http://localhost:8501")
            print("   2. 🔍 Run health check: python health_check.py")
            print("   3. 📝 Review logs in logs/ directory")
            print("   4. 📋 Check deployment report: DEPLOYMENT_REPORT.md")
        else:
            print("   1. 📝 Review deployment logs for errors")
            print("   2. 🔧 Fix any failed components")
            print("   3. 🔄 Retry deployment if needed")
        
        # Save detailed report
        report_file = f"deployment_report_{mode}_{report['deployment_id']}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"\n💾 Detailed report saved: {report_file}")
        
        return report
        
    except Exception as e:
        print(f"\n❌ Deployment failed: {e}")
        if verbose:
            import traceback
            traceback.print_exc()
        return None

def main():
    """Main CLI function"""
    parser = argparse.ArgumentParser(
        description="AiCan 2.0 Enterprise Deployment System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python deploy_enterprise.py                    # Interactive mode
  python deploy_enterprise.py --mode development # Deploy development mode
  python deploy_enterprise.py --mode production  # Deploy production mode
  python deploy_enterprise.py --list             # List deployment modes
  python deploy_enterprise.py --mode enterprise --verbose  # Verbose deployment
        """
    )
    
    parser.add_argument(
        '--mode', '-m',
        choices=list(DEPLOYMENT_CONFIGS.keys()),
        help='Deployment mode'
    )
    
    parser.add_argument(
        '--list', '-l',
        action='store_true',
        help='List available deployment modes'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )
    
    parser.add_argument(
        '--interactive', '-i',
        action='store_true',
        help='Run in interactive mode'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.verbose)
    
    # Print banner
    print_banner()
    
    # Handle list mode
    if args.list:
        print_deployment_modes()
        return
    
    async def deploy():
        # Determine deployment mode
        if args.mode:
            mode = args.mode
        elif args.interactive or not args.mode:
            mode = await interactive_deployment()
            if not mode:
                return
        else:
            print("❌ No deployment mode specified. Use --mode or --interactive")
            return
        
        # Run deployment
        report = await run_deployment(mode, args.verbose)
        
        if report and report['overall_status'] == 'success':
            print(f"\n🎉 Deployment completed successfully!")
            print(f"🚀 AiCan 2.0 Enterprise is now ready for {mode} use!")
        elif report and report['overall_status'] == 'partial':
            print(f"\n⚠️  Deployment completed with warnings.")
            print(f"🔧 Some components may need attention.")
        else:
            print(f"\n❌ Deployment failed.")
            print(f"📝 Check logs and try again.")
    
    # Run deployment
    try:
        asyncio.run(deploy())
    except KeyboardInterrupt:
        print(f"\n\n❌ Deployment cancelled by user.")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    main()