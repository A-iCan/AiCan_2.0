#!/usr/bin/env python3
"""
Gemmie Agent Demo Script
Demonstrates the capabilities of the Gemmie Agent for Gemini CLI integration.
"""

import asyncio
import time
from pathlib import Path
import sys

# Add AiCan to Python path
current_dir = Path(__file__).parent.absolute()
aican_root = current_dir.parent
sys.path.insert(0, str(aican_root))

from aican.agents.registry import create_agent
from aican.agents.gemini_cli_agent import create_gemmie_agent, launch_gemmie_for_cli
from aican.state.models import AiCanAgentState


def print_section(title: str):
    """Print a formatted section header."""
    print(f"\n{'='*60}")
    print(f"🔮 {title}")
    print(f"{'='*60}")


def print_subsection(title: str):
    """Print a formatted subsection header."""
    print(f"\n🔸 {title}")
    print("-" * 40)


async def demo_basic_functionality():
    """Demonstrate basic Gemmie Agent functionality."""
    print_section("GEMMIE AGENT BASIC FUNCTIONALITY DEMO")
    
    print_subsection("Creating Gemmie Agent via Registry")
    agent = create_agent('gemmie')
    print(f"✅ Agent Created: {agent.agent_id}")
    print(f"✅ Capabilities: {len(agent.capabilities)}")
    
    print_subsection("Testing Different Task Types")
    
    test_cases = [
        {
            "name": "Code Assistance",
            "message": "Help me write a Python function to reverse a string",
            "expected_type": "code_related"
        },
        {
            "name": "Workflow Orchestration", 
            "message": "Coordinate a deployment workflow for my application",
            "expected_type": "orchestration"
        },
        {
            "name": "Gemini CLI Help",
            "message": "What can you do in Gemini CLI?",
            "expected_type": "gemini_specific"
        },
        {
            "name": "General Assistance",
            "message": "I need help planning my project",
            "expected_type": "general"
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{i}. {test_case['name']}")
        print(f"   Query: {test_case['message']}")
        
        state = AiCanAgentState({
            'messages': [{'content': test_case['message'], 'role': 'user'}],
            'session_id': f'demo_session_{i}'
        })
        
        start_time = time.time()
        result = await agent.execute(state)
        execution_time = time.time() - start_time
        
        print(f"   ✅ Success: {result.get('success', False)}")
        print(f"   ⏱️  Time: {execution_time:.2f}s")
        if result.get('success'):
            response_preview = result.get('response', '')[:100] + '...'
            print(f"   📝 Response Preview: {response_preview}")
        else:
            print(f"   ❌ Error: {result.get('error', 'Unknown error')}")


async def demo_cli_integration():
    """Demonstrate CLI integration capabilities."""
    print_section("GEMINI CLI INTEGRATION DEMO")
    
    print_subsection("Launching Gemmie for CLI")
    
    # Simulate CLI context
    cli_context = {
        "session_id": "demo_cli_session",
        "user": "demo_user",
        "working_directory": "/demo/project",
        "environment": "development"
    }
    
    gemmie = create_gemmie_agent(cli_context)
    print(f"✅ CLI Context: {gemmie.cli_session_id}")
    
    print_subsection("Initializing Sub-Agents")
    await gemmie.initialize_sub_agents()
    
    tu_available = gemmie.tu_agent is not None
    code_available = gemmie.code_agent is not None
    
    print(f"   🤖 Tu Agent: {'✅ Available' if tu_available else '❌ Not available'}")
    print(f"   💻 Code Agent: {'✅ Available' if code_available else '❌ Not available'}")
    
    print_subsection("Session Summary")
    summary = await gemmie.get_session_summary()
    
    print(f"   📊 Session ID: {summary['session_id']}")
    print(f"   🎯 Capabilities: {len(summary['agent_info']['capabilities'])}")
    print(f"   📈 Success Rate: {summary['session_stats']['success_rate']:.1%}")
    print(f"   🛠️  Available Tools: {len(summary['gemini_tools'])}")


async def demo_task_delegation():
    """Demonstrate task delegation to sub-agents."""
    print_section("TASK DELEGATION DEMO")
    
    gemmie = create_gemmie_agent()
    await gemmie.initialize_sub_agents()
    
    delegation_scenarios = [
        {
            "name": "Code Task → Code Agent",
            "task": "Create a Python class for handling JSON data",
            "expected_delegation": "code_agent"
        },
        {
            "name": "Complex Workflow → Tu Agent", 
            "task": "Orchestrate a full deployment pipeline with monitoring",
            "expected_delegation": "tu_agent"
        },
        {
            "name": "CLI Guidance → Direct Handling",
            "task": "How do I optimize my Gemini CLI usage?", 
            "expected_delegation": "gemmie_direct"
        }
    ]
    
    for i, scenario in enumerate(delegation_scenarios, 1):
        print_subsection(f"{i}. {scenario['name']}")
        print(f"   Task: {scenario['task']}")
        
        state = AiCanAgentState({
            'messages': [{'content': scenario['task'], 'role': 'user'}],
            'session_id': f'delegation_demo_{i}'
        })
        
        result = await gemmie.execute(state)
        
        print(f"   ✅ Completed: {result.get('success', False)}")
        
        # Check if delegation occurred as expected
        delegated_to = result.get('metadata', {}).get('delegated_to', 'gemmie_direct')
        print(f"   🔄 Delegated to: {delegated_to}")
        
        if result.get('success'):
            print(f"   📋 Task Type: {result.get('metadata', {}).get('task_type', 'unknown')}")


async def demo_cli_launcher():
    """Demonstrate the CLI launcher functionality."""
    print_section("CLI LAUNCHER DEMO")
    
    print_subsection("Launcher Capabilities")
    
    # This would normally be imported from the launcher module
    from scripts.gemini_cli_launcher import GeminiCLILauncher
    
    launcher = GeminiCLILauncher()
    print(f"✅ Launcher created")
    print(f"✅ Config sections: {len(launcher.config)}")
    
    print_subsection("Configuration Overview")
    config_summary = {
        "Auto Launch": launcher.config['gemmie_agent']['auto_launch'],
        "Integration Mode": launcher.config['gemmie_agent']['integration_mode'],
        "Sub-agents Enabled": launcher.config['gemmie_agent']['enable_sub_agents'],
        "Code Assistance": launcher.config['agent_capabilities']['code_assistance'],
        "Orchestration": launcher.config['agent_capabilities']['orchestration']
    }
    
    for key, value in config_summary.items():
        print(f"   📋 {key}: {value}")
    
    print_subsection("Launcher Initialization Test")
    success = await launcher.launch()
    print(f"   {'✅' if success else '❌'} Initialization: {success}")
    
    if success and launcher.gemmie_agent:
        print(f"   🔮 Gemmie Agent Ready: {launcher.gemmie_agent.cli_session_id}")


async def demo_performance_metrics():
    """Demonstrate performance tracking and metrics."""
    print_section("PERFORMANCE METRICS DEMO")
    
    gemmie = create_gemmie_agent()
    
    print_subsection("Executing Multiple Tasks for Metrics")
    
    tasks = [
        "What is Gemmie Agent?",
        "Help with Python development",
        "Show CLI status",
        "Optimize my workflow",
        "Generate documentation"
    ]
    
    start_time = time.time()
    
    for i, task in enumerate(tasks, 1):
        state = AiCanAgentState({
            'messages': [{'content': task, 'role': 'user'}],
            'session_id': f'metrics_demo_{i}'
        })
        
        task_start = time.time()
        result = await gemmie.execute(state)
        task_time = time.time() - task_start
        
        status = "✅" if result.get('success') else "❌"
        print(f"   {status} Task {i}: {task_time:.2f}s - {task[:30]}...")
    
    total_time = time.time() - start_time
    
    print_subsection("Session Metrics")
    summary = await gemmie.get_session_summary()
    
    print(f"   ⏱️  Total Time: {total_time:.2f}s")
    print(f"   📊 Tasks Completed: {summary['session_stats']['completed_tasks']}")
    print(f"   📈 Success Rate: {summary['session_stats']['success_rate']:.1%}")
    print(f"   🎯 Average Time: {total_time / len(tasks):.2f}s per task")


async def main():
    """Run the complete demo."""
    print("🔮 GEMMIE AGENT COMPREHENSIVE DEMO")
    print("=" * 60)
    print("This demo showcases the capabilities of the Gemmie Agent")
    print("for Gemini CLI integration and agent orchestration.")
    print("=" * 60)
    
    demos = [
        ("Basic Functionality", demo_basic_functionality),
        ("CLI Integration", demo_cli_integration), 
        ("Task Delegation", demo_task_delegation),
        ("CLI Launcher", demo_cli_launcher),
        ("Performance Metrics", demo_performance_metrics)
    ]
    
    for name, demo_func in demos:
        try:
            await demo_func()
            print(f"\n✅ {name} demo completed successfully!")
        except Exception as e:
            print(f"\n❌ {name} demo failed: {e}")
        
        # Small delay between demos
        await asyncio.sleep(1)
    
    print_section("DEMO COMPLETE")
    print("🎉 Gemmie Agent demonstration finished!")
    print("\n📚 Next Steps:")
    print("• Try the CLI launcher: python scripts/gemini_cli_launcher.py")
    print("• Read the documentation: docs/GEMMIE_AGENT.md")
    print("• Integrate with Gemini CLI for full experience")
    print("• Customize configuration in config/gemini_cli_config.json")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 Demo interrupted by user. Goodbye!")
    except Exception as e:
        print(f"\n❌ Demo failed with error: {e}")
        sys.exit(1)