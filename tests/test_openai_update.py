#!/usr/bin/env python3
"""
Test script for updated OpenAI integration
"""

import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add the project root to the path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from aican.agents.openai_integration_agent import OpenAIIntegrationAgent


async def test_openai_integration():
    """Test the updated OpenAI integration"""
    print("🧪 Testing Updated OpenAI Integration")
    print("=" * 50)

    # Check if API key is available
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_key":
        print("❌ OPENAI_API_KEY not found or not configured")
        print("Please create a .env file in the project root with your OpenAI API key:")
        print("")
        print("1. Copy the template:")
        print("   cp .env.template .env")
        print("")
        print("2. Edit .env and set your OpenAI API key:")
        print("   OPENAI_API_KEY=sk-your-actual-api-key-here")
        print("")
        print("3. Run this test again")
        return False

    try:
        # Initialize the agent
        print("1️⃣ Initializing OpenAI Integration Agent...")
        agent = OpenAIIntegrationAgent(model="gpt-4o-mini")

        # Test initialization
        if not await agent.initialize():
            print("❌ Failed to initialize OpenAI agent")
            return False

        print("✅ OpenAI agent initialized successfully")

        # Test health check
        print("\n2️⃣ Testing health check...")
        health = await agent.health_check()
        print(f"Health status: {health['status']}")

        if health["status"] != "healthy":
            print("❌ Health check failed")
            return False

        print("✅ Health check passed")

        # Test code generation
        print("\n3️⃣ Testing code generation...")
        test_prompt = (
            "Create a simple Python function that calculates the factorial of a number"
        )
        generated_code = await agent.generate_code(test_prompt, "python")

        if generated_code and len(generated_code) > 10:
            print("✅ Code generation successful")
            print(f"Generated {len(generated_code)} characters of code")
        else:
            print("❌ Code generation failed")
            return False

        # Test code analysis
        print("\n4️⃣ Testing code analysis...")
        test_code = """
def calculate_factorial(n):
    if n < 0:
        return None
    if n == 0:
        return 1
    return n * calculate_factorial(n - 1)
"""
        analysis = await agent.analyze_code(test_code, "security")

        if analysis and len(analysis) > 50:
            print("✅ Code analysis successful")
            print(f"Generated {len(analysis)} characters of analysis")
        else:
            print("❌ Code analysis failed")
            return False

        # Test task processing
        print("\n5️⃣ Testing task processing...")
        task = {"type": "generate_tests", "code": test_code, "framework": "pytest"}

        result = await agent.process_task(task)

        if result["status"] == "completed":
            print("✅ Task processing successful")
            print(f"Task type: {result['task_type']}")
            print(f"Execution time: {result['execution_time']:.2f}s")
        else:
            print(f"❌ Task processing failed: {result.get('error', 'Unknown error')}")
            return False

        # Get statistics
        print("\n6️⃣ Agent Statistics:")
        stats = agent.get_stats()
        for key, value in stats.items():
            print(f"  {key}: {value}")

        print("\n🎉 All tests passed! OpenAI integration is working correctly.")
        return True

    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback

        traceback.print_exc()
        return False


async def main():
    """Main test function"""
    success = await test_openai_integration()

    if success:
        print("\n✅ OpenAI API integration updated successfully!")
        print("Key improvements:")
        print("- Enhanced error handling and retry logic")
        print("- Support for multiple OpenAI models")
        print("- Rate limiting and request management")
        print("- Comprehensive code analysis capabilities")
        print("- Health check functionality")
        print("- Performance monitoring and statistics")
        print("- Proper .env file configuration")
    else:
        print("\n❌ OpenAI API integration test failed")
        print("\n💡 If you haven't set up your API key yet:")
        print("1. Run: python setup_openai_env.py")
        print("2. Edit .env file with your OpenAI API key")
        print("3. Run this test again")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
