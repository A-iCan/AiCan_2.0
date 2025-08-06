#!/usr/bin/env python3
"""
AiCan 2.0 Agent Structure Validation Script
Validates that all agent directories and CLAUDE.md files are properly configured
"""

import os
import sys
from pathlib import Path

def validate_agent_structure():
    """Validate the agent directory structure and CLAUDE.md files"""
    
    print("🔍 AiCan 2.0 Agent Structure Validation")
    print("=" * 50)
    
    base_path = Path(".")
    claude_path = base_path / ".claude" / "agents"
    
    # Expected agents and their key requirements
    expected_agents = {
        "tu": {
            "title": "Tu Orchestrator Agent",
            "required_sections": ["Context", "Instructions", "Examples", "Standards and Guidelines", "Dependencies", "Quality Assurance", "Expectations"]
        },
        "workflow": {
            "title": "Workflow",
            "required_sections": ["Context", "Instructions", "Examples", "Dependencies"]
        },
        "deployment": {
            "title": "Deployment",
            "required_sections": ["Context", "Instructions", "Examples", "Dependencies"]
        },
        "security": {
            "title": "Security Agent", 
            "required_sections": ["Context", "Instructions", "Examples", "Dependencies"]
        },
        "monitoring": {
            "title": "Monitoring",
            "required_sections": ["Context", "Instructions", "Examples", "Dependencies"]
        }
    }
    
    validation_results = []
    total_checks = 0
    passed_checks = 0
    
    # Check if base structure exists
    total_checks += 1
    if claude_path.exists():
        print("✅ .claude/agents/ directory exists")
        passed_checks += 1
    else:
        print("❌ .claude/agents/ directory missing")
        return False
    
    # Validate each agent
    for agent_name, requirements in expected_agents.items():
        print(f"\n📁 Validating {agent_name} agent...")
        
        agent_path = claude_path / agent_name
        claude_md_path = agent_path / "CLAUDE.md"
        
        # Check directory exists
        total_checks += 1
        if agent_path.exists():
            print(f"  ✅ Directory .claude/agents/{agent_name}/ exists")
            passed_checks += 1
        else:
            print(f"  ❌ Directory .claude/agents/{agent_name}/ missing")
            continue
        
        # Check CLAUDE.md exists
        total_checks += 1
        if claude_md_path.exists():
            print(f"  ✅ CLAUDE.md file exists")
            passed_checks += 1
            
            # Validate content
            try:
                with open(claude_md_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Check for title
                total_checks += 1
                if requirements["title"] in content:
                    print(f"  ✅ Title contains '{requirements['title']}'")
                    passed_checks += 1
                else:
                    print(f"  ❌ Title missing or incorrect")
                
                # Check for required sections
                for section in requirements["required_sections"]:
                    total_checks += 1
                    if f"## {section}" in content:
                        print(f"  ✅ Section '{section}' present")
                        passed_checks += 1
                    else:
                        print(f"  ❌ Section '{section}' missing")
                
                # Check file size (should be substantial)
                total_checks += 1
                if len(content) > 500:
                    print(f"  ✅ Content length adequate ({len(content)} chars)")
                    passed_checks += 1
                else:
                    print(f"  ❌ Content too short ({len(content)} chars)")
                    
            except Exception as e:
                print(f"  ❌ Error reading CLAUDE.md: {e}")
                
        else:
            print(f"  ❌ CLAUDE.md file missing")
    
    # Overall validation results
    print("\n" + "=" * 50)
    print("📊 VALIDATION RESULTS")
    print("=" * 50)
    
    success_rate = (passed_checks / total_checks * 100) if total_checks > 0 else 0
    
    print(f"Total Checks: {total_checks}")
    print(f"Passed: {passed_checks}")
    print(f"Failed: {total_checks - passed_checks}")
    print(f"Success Rate: {success_rate:.1f}%")
    
    if success_rate >= 90:
        print("\n🎉 VALIDATION PASSED - Agent structure is properly configured!")
        print("✅ Ready for multi-agent orchestration implementation")
        return True
    elif success_rate >= 70:
        print("\n⚠️ VALIDATION PARTIAL - Some issues found")
        print("🔧 Minor fixes needed before full deployment")
        return False
    else:
        print("\n❌ VALIDATION FAILED - Significant issues found")
        print("🛠️ Major restructuring needed")
        return False

def main():
    """Main validation function"""
    try:
        success = validate_agent_structure()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"💥 Validation error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
