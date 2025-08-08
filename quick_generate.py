#!/usr/bin/env python3
"""Quick code generation using OpenAI"""

import os
import sys
import asyncio
from pathlib import Path

# Set up environment
os.environ["OPENAI_API_KEY"] = open(".env").read().split("OPENAI_os.getenv("API_KEY", "default_value")\n")[0]

from aican.agents.openai_integration_agent import OpenAIIntegrationAgent

async def quick_generate(prompt: str):
    agent = OpenAIIntegrationAgent()
    await agent.initialize()
    
    print("\n🤖 Generating code...\n")
    code = await agent.generate_code(prompt, "python")
    
    # Save to file
    output_file = Path("generated_code.py")
    with open(output_file, "w") as f:
        f.write(code)
    
    print(f"✅ Code saved to: {output_file}")
    print("\n" + "="*50)
    print(code[:500] + "..." if len(code) > 500 else code)
    print("="*50)
    
    return output_file

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python quick_generate.py 'your prompt here'")
        sys.exit(1)
    
    prompt = " ".join(sys.argv[1:])
    asyncio.run(quick_generate(prompt))
