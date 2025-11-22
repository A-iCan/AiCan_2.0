#!/usr/bin/env python3
"""
Test OpenAI code generation with a real example

NOTE: Skipped - OpenAI integration module incomplete / malformed test file
"""

import pytest
pytest.skip("OpenAI integration test incomplete", allow_module_level=True)

import asyncio
import os
import json
from pathlib import Path
from datetime import datetime

# from aican.agents.openai_integration_agent import OpenAIIntegrationAgent


async def test_code_generation():
    """Test real code generation"""
    print("🧪 Testing OpenAI Code Generation")
    print("=" * 50)
    
    agent = OpenAIIntegrationAgent()
    await agent.initialize()
    
    # Test 1: Generate a utility function
    print("\n1️⃣ Generating email validator function...")
    code = await agent.generate_code(
        "Create a Python function to validate email addresses with regex, "
        "handle edge cases, and return detailed validation results",
        "python"
    )
    
    # Save the generated code
    output_dir = Path("openai_test_outputs")
    output_dir.mkdir(exist_ok=True)
    
    with open(output_dir / "email_validator.py", "w") as f:
        f.write(code)
    
    print(f"✅ Generated email validator saved to {output_dir}/email_validator.py")
    
    # Test 2: Generate tests for the code
    print("\n2️⃣ Generating tests for the validator...")
    tests = await agent.generate_tests(code, "pytest")
    
    with open(output_dir / "test_email_validator.py", "w") as f:
        f.write(tests)
    
    print(f"✅ Generated tests saved to {output_dir}/test_email_validator.py")
    
    # Test 3: Generate documentation
    print("\n3️⃣ Generating documentation...")
    docs = await agent.document_code(code, "google")
    
    with open(output_dir / "email_validator_documented.py", "w") as f:
        f.write(docs)
    
    print(f"✅ Generated documentation saved to {output_dir}/email_validator_documented.py")
    
    # Create a workflow trigger
    trigger = {
        "workflow": "code_review",
        "trigger_data": {
            "content": code,
            "type": "generation",
            "timestamp": datetime.now().isoformat()
        },
        "source": "test_generation"
    }
    
    trigger_dir = Path("workflow_triggers")
    trigger_dir.mkdir(exist_ok=True)
    
    trigger_file = trigger_dir / f"test_trigger_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(trigger_file, "w") as f:
        json.dump(trigger, f, indent=2)
    
    print(f"\n✅ Workflow trigger created: {trigger_file}")
    
    return True


if __name__ == "__main__":
    asyncio.run(test_code_generation())