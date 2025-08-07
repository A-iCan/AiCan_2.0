#!/usr/bin/env python3
"""Quick test for OpenAI Integration Agent"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Load environment variables from .env file
import os
def load_env():
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        with open(env_file, 'r') as f:
            for line in f:
                if line.strip() and not line.startswith('#') and '=' in line:
                    key, value = line.strip().split('=', 1)
                    os.environ[key] = value

load_env()

from aican.agents.openai_integration_agent import OpenAIIntegrationAgent


async def test_openai_agent():
    """Test the OpenAI integration agent"""
    print("🤖 Testing OpenAI Integration Agent...")
    
    # Create and initialize agent
    agent = OpenAIIntegrationAgent()
    
    print("🔧 Initializing agent...")
    success = await agent.initialize()
    
    if not success:
        print("❌ Failed to initialize agent")
        return False
        
    print("✅ Agent initialized successfully")
    
    # Test code generation
    print("\n📝 Testing code generation...")
    try:
        code = await agent.generate_code("Create a function that adds two numbers", "python")
        print(f"✅ Generated code: {code[:100]}...")
        
        # Test documentation
        print("\n📚 Testing documentation generation...")
        docs = await agent.document_code(code, "google")
        print(f"✅ Generated docs: {docs[:100]}...")
        
        print("\n🎉 All tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        return False


if __name__ == "__main__":
    result = asyncio.run(test_openai_agent())
    sys.exit(0 if result else 1)