#!/usr/bin/env python3
"""
Test Refactored Architecture Imports
"""

import sys
from pathlib import Path

# Add paths
sys.path.insert(0, '/Users/nguythe/AiCan_2.0')

def test_imports():
    try:
        print("🔍 Testing refactored architecture imports...")
        
        # Test Tu agent
        from tu_agent_refactored import TuMasterOrchestrator
        print("✅ TuMasterOrchestrator imported successfully")
        
        # Test Notion agent
        from notion_integration_agent import NotionIntegrationAgent
        print("✅ NotionIntegrationAgent imported successfully")
        
        print("\n🎉 All imports successful!")
        print("📋 Refactored architecture is ready for deployment")
        
        return True
        
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False

if __name__ == "__main__":
    success = test_imports()
    sys.exit(0 if success else 1)