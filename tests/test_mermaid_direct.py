#!/usr/bin/env python3
"""
Direct test for mermaid detection to verify it works outside bash context
"""
import asyncio

# NOTE: llm_asset_notion_integrator module doesn't exist - tests will be skipped
try:
    from llm_asset_notion_integrator import AssetDetector, LLMSource
    NOTION_INTEGRATOR_AVAILABLE = True
except ImportError:
    NOTION_INTEGRATOR_AVAILABLE = False
    # Create dummy classes to allow test collection
    class AssetDetector: pass
    class LLMSource: pass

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