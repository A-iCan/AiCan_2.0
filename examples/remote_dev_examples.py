"""
Remote Development Workflow Examples

This module demonstrates various ways to use the AiCan Remote Development
workflow for setting up enterprise VS Code environments.
"""

import asyncio
from typing import Dict, Any
import json
from datetime import datetime

# Import AiCan components
from aican.orchestrator.remote_dev_integration import (
    RemoteDevelopmentOrchestrator,
    orchestrate_remote_development,
    execute_remote_dev_template,
    REMOTE_DEV_TASK_TEMPLATES
)
from aican.workflows.remote_dev_workflow import (
    setup_enterprise_remote_dev,
    harden_remote_security,
    setup_ai_development_tools,
    quick_remote_setup
)


class RemoteDevelopmentExamples:
    """Collection of remote development workflow examples"""
    
    @staticmethod
    async def example_1_quick_setup():
        """Example 1: Quick setup for immediate use"""
        print("\n" + "="*60)
        print("Example 1: Quick VS Code Remote Setup")
        print("="*60)
        
        # Method 1: Using the workflow directly
        result = await quick_remote_setup()
        
        print(f"✓ Setup completed: {result['success']}")
        print(f"✓ Estimated time: {result.get('estimated_time', 'unknown')}")
        print(f"✓ Setup script: {result.get('setup_script', 'Not available')[:100]}...")
        
        return result
    
    @staticmethod
    async def example_2_enterprise_setup():
        """Example 2: Full enterprise setup with all features"""
        print("\n" + "="*60)
        print("Example 2: Enterprise VS Code Remote Development")
        print("="*60)
        
        # Custom requirements
        requirements = {
            "security_level": "enterprise",
            "ai_integration": True,
            "monitoring": True,
            "multi_device": True,
            "compliance": ["NIST", "CISA"]
        }
        
        # Method 2: Using the workflow with custom requirements
        result = await setup_enterprise_remote_dev(requirements=requirements)
        
        print(f"✓ Enterprise setup: {result['success']}")
        print(f"✓ Phases completed: {result.get('phases_completed', 0)}")
        print(f"✓ Deployment package created: {'deployment_package' in result}")
        
        # Show deployment summary
        if result.get('success') and 'deployment_package' in result:
            package = result['deployment_package']
            print("\nDeployment Package Contents:")
            print(f"  - Scripts: {len(package.get('scripts', {}))}")
            print(f"  - Configurations: {len(package.get('configurations', {}))}")
            print(f"  - Documentation: {len(package.get('documentation', {}))}")
        
        return result
    
    @staticmethod
    async def example_3_security_hardening():
        """Example 3: Security-focused setup"""
        print("\n" + "="*60)
        print("Example 3: Security Hardening for Remote Development")
        print("="*60)
        
        # Method 3: Security hardening only
        result = await harden_remote_security()
        
        print(f"✓ Security hardening: {result['success']}")
        
        if result.get('success'):
            print("\nSecurity Features Applied:")
            print("  - SSH hardening script")
            print("  - Firewall configuration") 
            print("  - Intrusion detection setup")
            print("  - Audit logging configuration")
            
            # Show compliance status
            if 'compliance' in result:
                print("\nCompliance Status:")
                for standard, status in result['compliance'].items():
                    print(f"  - {standard}: {'✓' if status else '✗'}")
        
        return result
    
    @staticmethod
    async def example_4_ai_integration():
        """Example 4: AI tools integration for productivity"""
        print("\n" + "="*60)
        print("Example 4: AI-Powered Development Setup")
        print("="*60)
        
        # Method 4: AI integration focus
        result = await setup_ai_development_tools()
        
        print(f"✓ AI integration: {result['success']}")
        
        if result.get('success'):
            print("\nAI Features Enabled:")
            features = result.get('features', {})
            for feature, enabled in features.items():
                if enabled:
                    print(f"  - {feature}: ✓")
            
            print(f"\nProductivity Gain: {result.get('productivity_gain', 'Unknown')}")
        
        return result
    
    @staticmethod
    async def example_5_orchestrator_integration():
        """Example 5: Using the orchestrator for complex workflows"""
        print("\n" + "="*60)
        print("Example 5: Orchestrator-Driven Setup")
        print("="*60)
        
        # Method 5: Using the orchestrator with natural language
        task = "Set up a complete VS Code remote development environment with enterprise security, GitHub Copilot integration, and 24/7 monitoring"
        
        print(f"Task: {task}\n")
        
        result = await orchestrate_remote_development(task)
        
        print(f"✓ Orchestration completed: {result.get('status', 'unknown')}")
        print(f"✓ Workflow ID: {result.get('workflow_id', 'unknown')}")
        
        # Show execution summary
        if 'phases' in result:
            print("\nExecution Phases:")
            for phase, status in result['phases'].items():
                print(f"  - {phase}: {status}")
        
        return result
    
    @staticmethod
    async def example_6_template_execution():
        """Example 6: Using predefined templates"""
        print("\n" + "="*60)
        print("Example 6: Template-Based Setup")
        print("="*60)
        
        print("Available Templates:")
        for name, description in REMOTE_DEV_TASK_TEMPLATES.items():
            print(f"  - {name}: {description}")
        
        # Execute enterprise template
        print("\nExecuting 'enterprise_setup' template...")
        result = await execute_remote_dev_template("enterprise_setup")
        
        print(f"\n✓ Template execution: {result.get('status', 'unknown')}")
        
        return result
    
    @staticmethod
    async def example_7_custom_workflow():
        """Example 7: Custom workflow with specific requirements"""
        print("\n" + "="*60)
        print("Example 7: Custom Workflow Configuration")
        print("="*60)
        
        # Create custom orchestrator
        orchestrator = RemoteDevelopmentOrchestrator()
        
        # Define custom task with specific requirements
        custom_task = """
        Set up VS Code remote development with:
        - SSH access only (no tunnels)
        - Maximum security with MFA
        - Copilot and Copilot Chat
        - Real-time monitoring with Prometheus export
        - Automated daily security audits
        """
        
        print(f"Custom Task: {custom_task.strip()}\n")
        
        # Execute custom workflow
        result = await orchestrator.run(custom_task)
        
        print(f"✓ Custom workflow: {result.get('status', 'unknown')}")
        
        # Extract specific configurations
        if 'state' in result and 'artifacts' in result['state']:
            print("\nGenerated Configurations:")
            for artifact_id, artifact in result['state']['artifacts'].items():
                if 'configuration' in artifact.get('content', {}):
                    print(f"  - {artifact_id}: {artifact['type']}")
        
        return result
    
    @staticmethod
    async def example_8_monitoring_dashboard():
        """Example 8: Setting up monitoring and dashboards"""
        print("\n" + "="*60)
        print("Example 8: Monitoring and Dashboard Setup")
        print("="*60)
        
        # Focus on monitoring setup
        monitoring_task = "Set up comprehensive monitoring for VS Code remote development with custom dashboards and alerts"
        
        result = await orchestrate_remote_development(monitoring_task)
        
        print(f"✓ Monitoring setup: {result.get('status', 'unknown')}")
        
        # Show monitoring features if available
        if result.get('status') == 'completed':
            print("\nMonitoring Features:")
            print("  - Health check dashboard")
            print("  - Resource usage metrics")
            print("  - Connection tracking")
            print("  - Alert configuration")
            print("  - SLA compliance monitoring")
        
        return result


async def run_all_examples():
    """Run all examples in sequence"""
    examples = RemoteDevelopmentExamples()
    
    print("🚀 AiCan Remote Development Workflow Examples")
    print("=" * 60)
    
    # Run each example
    results = {}
    
    try:
        # Quick examples
        results['quick_setup'] = await examples.example_1_quick_setup()
        await asyncio.sleep(1)  # Brief pause between examples
        
        results['security'] = await examples.example_3_security_hardening()
        await asyncio.sleep(1)
        
        results['ai_integration'] = await examples.example_4_ai_integration()
        await asyncio.sleep(1)
        
        # Complex examples
        results['enterprise'] = await examples.example_2_enterprise_setup()
        await asyncio.sleep(1)
        
        results['orchestrator'] = await examples.example_5_orchestrator_integration()
        await asyncio.sleep(1)
        
        results['template'] = await examples.example_6_template_execution()
        await asyncio.sleep(1)
        
        results['custom'] = await examples.example_7_custom_workflow()
        await asyncio.sleep(1)
        
        results['monitoring'] = await examples.example_8_monitoring_dashboard()
        
    except Exception as e:
        print(f"\n❌ Error running examples: {str(e)}")
        return None
    
    # Summary
    print("\n" + "="*60)
    print("📊 Examples Summary")
    print("="*60)
    
    success_count = sum(1 for r in results.values() if r and r.get('success'))
    print(f"✓ Successful examples: {success_count}/{len(results)}")
    
    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = f"remote_dev_examples_results_{timestamp}.json"
    
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n📄 Results saved to: {results_file}")
    
    return results


async def interactive_example():
    """Interactive example for custom workflows"""
    print("🎯 Interactive Remote Development Setup")
    print("="*60)
    
    print("\nChoose setup type:")
    print("1. Quick Setup (5 minutes)")
    print("2. Enterprise Setup (30 minutes)")
    print("3. Security Hardening Only")
    print("4. AI Integration Only")
    print("5. Custom Configuration")
    
    choice = input("\nEnter choice (1-5): ").strip()
    
    if choice == "1":
        result = await quick_remote_setup()
    elif choice == "2":
        result = await setup_enterprise_remote_dev()
    elif choice == "3":
        result = await harden_remote_security()
    elif choice == "4":
        result = await setup_ai_development_tools()
    elif choice == "5":
        task = input("\nDescribe your custom requirements: ").strip()
        result = await orchestrate_remote_development(task)
    else:
        print("Invalid choice")
        return
    
    print(f"\n✓ Setup completed: {result.get('success', False)}")
    
    if result.get('success'):
        print("\nNext steps:")
        if 'next_steps' in result:
            for step in result['next_steps']:
                print(f"  - {step}")
        else:
            print("  - Review generated scripts")
            print("  - Run deployment commands")
            print("  - Test remote connections")


# Main entry point
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        asyncio.run(interactive_example())
    else:
        asyncio.run(run_all_examples())