#!/usr/bin/env python3
"""
SOLID Workflow System Demonstration

This script demonstrates the refactored workflow system that follows SOLID principles.
It shows how the system is more maintainable, testable, and extensible.
"""

import asyncio
import sys
import tempfile
import os

# Add current directory to path
sys.path.insert(0, '/home/runner/work/AiCan_2.0/AiCan_2.0')

from aican.orchestration.solid_orchestrator import SOLIDWorkflowOrchestrator
from aican.core.interfaces import ITaskHandler
from typing import Dict, Any, List


class CustomEmailHandler(ITaskHandler):
    """Custom task handler demonstrating extensibility (OCP)."""
    
    async def can_handle(self, task_type: str) -> bool:
        return task_type == "send_email"
    
    async def execute(self, task_data: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        parameters = task_data.get('parameters', {})
        to = parameters.get('to', 'unknown@example.com')
        subject = parameters.get('subject', 'No Subject')
        body = parameters.get('body', 'No Body')
        
        # Simulate sending email
        print(f"📧 Sending email to: {to}")
        print(f"   Subject: {subject}")
        print(f"   Body: {body}")
        
        return {
            'success': True,
            'to': to,
            'subject': subject,
            'message': f'Email sent to {to}'
        }
    
    async def validate(self, task_data: Dict[str, Any]) -> List[str]:
        errors = []
        parameters = task_data.get('parameters', {})
        
        if not parameters.get('to'):
            errors.append("Email 'to' field is required")
        if not parameters.get('subject'):
            errors.append("Email 'subject' field is required")
        
        return errors


async def demonstrate_solid_principles():
    """Demonstrate SOLID principles in action."""
    print("🚀 SOLID Workflow System Demonstration")
    print("=" * 60)
    
    # Create temporary database for demonstration
    fd, temp_db = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    
    try:
        # Initialize orchestrator with dependency injection
        config = {
            "database_path": temp_db,
            "auto_approve": True  # For demo purposes
        }
        
        orchestrator = SOLIDWorkflowOrchestrator(config=config)
        await orchestrator.initialize()
        
        print("✅ System initialized with SOLID principles:")
        print("   - Repository Pattern for data persistence")
        print("   - Strategy Pattern for task handlers")
        print("   - Dependency Injection for loose coupling")
        print("   - Interface Segregation for focused components")
        print()
        
        # Demonstrate Open/Closed Principle by adding custom handler
        print("🔧 Demonstrating Open/Closed Principle (OCP)")
        print("   Adding custom email handler without modifying existing code...")
        
        email_handler = CustomEmailHandler()
        await orchestrator.register_task_handler("send_email", email_handler)
        
        types = await orchestrator.get_supported_task_types()
        print(f"   Supported task types: {', '.join(types)}")
        print("   ✅ New task type added successfully!")
        print()
        
        # Create a workflow demonstrating multiple task types
        print("📋 Creating a multi-step workflow...")
        
        workflow_definition = {
            "name": "Customer Onboarding Workflow",
            "description": "Automated customer onboarding process",
            "requires_approval": False,  # Auto-approve for demo
            "tasks": [
                {
                    "id": "welcome_delay",
                    "type": "wait",
                    "parameters": {"duration": 0.1},
                    "description": "Brief pause before starting"
                },
                {
                    "id": "welcome_email", 
                    "type": "send_email",
                    "parameters": {
                        "to": "customer@example.com",
                        "subject": "Welcome to AiCan 2.0!",
                        "body": "Thank you for joining us. Your account is now active."
                    },
                    "description": "Send welcome email"
                },
                {
                    "id": "setup_check",
                    "type": "conditional",
                    "parameters": {
                        "condition": "True",  # Always true for demo
                        "true_tasks": ["completion_email"],
                        "false_tasks": []
                    },
                    "description": "Check if setup is complete"
                },
                {
                    "id": "completion_email",
                    "type": "send_email", 
                    "parameters": {
                        "to": "admin@example.com",
                        "subject": "Customer Onboarding Complete",
                        "body": "Customer onboarding workflow completed successfully."
                    },
                    "description": "Notify admin of completion"
                }
            ]
        }
        
        workflow_id = await orchestrator.create_workflow(workflow_definition)
        print(f"   ✅ Workflow created with ID: {workflow_id}")
        print()
        
        # Start workflow execution
        print("▶️  Starting workflow execution...")
        execution_id = await orchestrator.start_workflow_execution(
            workflow_id, 
            {"customer_name": "John Doe", "account_type": "premium"}
        )
        print(f"   ✅ Execution started with ID: {execution_id}")
        print()
        
        # Wait for execution to complete
        print("⏳ Executing workflow tasks...")
        await asyncio.sleep(1.0)  # Give time for tasks to complete
        
        # Check execution status
        execution = await orchestrator.get_execution(execution_id)
        
        print("📊 Execution Results:")
        print(f"   Status: {execution.get('status', 'unknown')}")
        print(f"   Workflow ID: {execution.get('workflow_id', 'unknown')}")
        
        if 'output' in execution and execution['output']:
            output = execution['output']
            print(f"   Success: {output.get('success', 'unknown')}")
            print(f"   Completed Tasks: {len(output.get('completed_tasks', []))}")
            print(f"   Failed Tasks: {len(output.get('failed_tasks', []))}")
        
        print()
        
        # Demonstrate system status
        print("📈 System Status:")
        status = await orchestrator.get_system_status()
        print(f"   Initialized: {status['initialized']}")
        print(f"   Task Types: {len(status['supported_task_types'])}")
        print(f"   Pending Approvals: {status['pending_approvals']}")
        print()
        
        # Demonstrate repository pattern
        print("🗄️  Demonstrating Repository Pattern:")
        workflows = await orchestrator.list_workflows()
        executions = await orchestrator.list_executions()
        
        print(f"   Total Workflows: {len(workflows)}")
        print(f"   Total Executions: {len(executions)}")
        print()
        
        # Show SOLID benefits
        print("🎯 SOLID Principles Benefits Demonstrated:")
        print()
        print("   ✅ Single Responsibility Principle (SRP):")
        print("      - WorkflowRepository: Only handles data persistence")
        print("      - TaskHandlerRegistry: Only manages task handlers") 
        print("      - ApprovalManager: Only handles approvals")
        print("      - WorkflowExecutor: Only executes workflows")
        print()
        
        print("   ✅ Open/Closed Principle (OCP):")
        print("      - Added new 'send_email' task handler without modifying existing code")
        print("      - System is open for extension, closed for modification")
        print()
        
        print("   ✅ Liskov Substitution Principle (LSP):")
        print("      - All task handlers implement ITaskHandler interface correctly")
        print("      - Can substitute any handler without breaking functionality")
        print()
        
        print("   ✅ Interface Segregation Principle (ISP):")
        print("      - Focused interfaces (ITaskHandler, IWorkflowRepository, etc.)")
        print("      - No component depends on methods it doesn't use")
        print()
        
        print("   ✅ Dependency Inversion Principle (DIP):")
        print("      - High-level modules depend on abstractions, not concretions")
        print("      - Easy to test with mocks and dependency injection")
        print()
        
        print("🌟 The refactored system is now:")
        print("   - More maintainable (clear separation of concerns)")
        print("   - More testable (dependency injection, focused components)")
        print("   - More extensible (plugin-style task handlers)")
        print("   - More robust (proper error handling and validation)")
        
    finally:
        # Cleanup
        os.unlink(temp_db)
    
    print("\n🎉 SOLID Workflow System demonstration complete!")


if __name__ == "__main__":
    asyncio.run(demonstrate_solid_principles())