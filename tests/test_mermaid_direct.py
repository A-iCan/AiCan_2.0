#!/usr/bin/env python3
"""
Direct test for mermaid detection to verify it works outside bash context
"""
import asyncio
from llm_asset_notion_integrator import AssetDetector, LLMSource

async def test_mermaid_direct():
    detector = AssetDetector()
    
    # Test mermaid detection directly
    mermaid_content = "```mermaid\ngraph TD\nA --> B\n```"
    
    print("Testing mermaid detection directly:")
    print(f"Content: {repr(mermaid_content)}")
    
    assets = await detector.detect_assets(mermaid_content, LLMSource.CLAUDE)
    
    print(f"Assets detected: {len(assets)}")
    for asset in assets:
        print(f"  - {asset.asset_type.value}: {asset.title}")
    
    return len(assets) > 0

if __name__ == "__main__":
    result = asyncio.run(test_mermaid_direct())
    print(f"Mermaid detection working: {result}")