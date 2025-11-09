"""Basic usage example of AiCan Agent System"""

import asyncio
from aican import AiCanOrchestrator


async def main():
    """Run a simple task through the orchestrator"""
    
    # Initialize the orchestrator
    orchestrator = AiCanOrchestrator()
    
    # Example 1: Simple code generation task
    print("Example 1: Code Generation")
    print("-" * 50)
    
    result = await orchestrator.run(
        initial_task="Create a Python function to calculate fibonacci numbers with memoization"
    )
    
    print(f"Success: {result['success']}")
    print(f"Confidence: {result['confidence']:.2f}")
    print(f"Artifacts produced: {len(result['artifacts'])}")
    print()
    
    # Example 2: Complex multi-agent task
    print("Example 2: Multi-Agent Workflow")
    print("-" * 50)
    
    complex_task = """
    Build a REST API for a todo list application with the following requirements:
    1. User authentication
    2. CRUD operations for todos
    3. Data validation
    4. Unit tests
    5. Deployment configuration
    """
    
    result = await orchestrator.run(
        initial_task=complex_task,
        workflow_id="todo_api_project"
    )
    
    print(f"Success: {result['success']}")
    print(f"Workflow ID: {result['workflow_id']}")
    print(f"Iterations: {result['iterations']}")
    print(f"Validation scores: {result['validation']}")
    
    # Print artifacts summary
    print("\nArtifacts produced:")
    for artifact_id, artifact in result['artifacts'].items():
        print(f"  - {artifact_id}: {artifact['type'].value} (confidence: {artifact['confidence_score']:.2f})")


if __name__ == "__main__":
    asyncio.run(main())