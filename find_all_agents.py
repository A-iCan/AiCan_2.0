#!/usr/bin/env python3
"""
Find and document all agent classes in the AiCan 2.0 repository
"""

import os
import ast
import json
from pathlib import Path
from typing import Dict, List, Set
from collections import defaultdict

class AgentFinder(ast.NodeVisitor):
    """AST visitor to find agent class definitions"""
    
    def __init__(self):
        self.agents = []
        
    def visit_ClassDef(self, node):
        # Check if class name contains 'Agent' or other agent-related keywords
        agent_keywords = ['Agent', 'Improver', 'Fixer', 'Executor', 'Producer', 
                         'Optimizer', 'Balancer', 'Breaker', 'Monitor', 'Orchestrator']
        
        if any(keyword in node.name for keyword in agent_keywords):
            # Get base classes
            bases = []
            for base in node.bases:
                if isinstance(base, ast.Name):
                    bases.append(base.id)
                elif isinstance(base, ast.Attribute):
                    bases.append(base.attr)
            
            # Get docstring
            docstring = ast.get_docstring(node) or ""
            
            self.agents.append({
                'name': node.name,
                'bases': bases,
                'docstring': docstring[:200] if docstring else "",
                'line': node.lineno
            })
        
        self.generic_visit(node)

def find_all_agents(root_dir: str) -> Dict[str, List[Dict]]:
    """Find all agent classes in the repository"""
    
    agents_by_file = defaultdict(list)
    excluded_dirs = {'__pycache__', '.git', 'node_modules', 'venv', '.venv', 'worktree-claude'}
    
    for root, dirs, files in os.walk(root_dir):
        # Remove excluded directories from search
        dirs[:] = [d for d in dirs if d not in excluded_dirs]
        
        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                relative_path = os.path.relpath(file_path, root_dir)
                
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    tree = ast.parse(content)
                    finder = AgentFinder()
                    finder.visit(tree)
                    
                    if finder.agents:
                        agents_by_file[relative_path] = finder.agents
                        
                except Exception as e:
                    print(f"Error processing {file_path}: {e}")
    
    return dict(agents_by_file)

def categorize_agents(agents_by_file: Dict[str, List[Dict]]) -> Dict[str, List[str]]:
    """Categorize agents by their type/purpose"""
    
    categories = defaultdict(list)
    
    for file_path, agents in agents_by_file.items():
        for agent in agents:
            name = agent['name']
            
            # Categorization logic
            if 'Tu' in name or 'Orchestrator' in name:
                categories['Orchestration & Coordination'].append(f"{name} ({file_path})")
            elif 'Claude' in name:
                categories['Claude Integration'].append(f"{name} ({file_path})")
            elif 'Workflow' in name:
                categories['Workflow Management'].append(f"{name} ({file_path})")
            elif 'Code' in name or 'Development' in name:
                categories['Code & Development'].append(f"{name} ({file_path})")
            elif 'Security' in name or 'Fixer' in name:
                categories['Security & Fixes'].append(f"{name} ({file_path})")
            elif 'Monitor' in name or 'Analytics' in name:
                categories['Monitoring & Analytics'].append(f"{name} ({file_path})")
            elif 'Deploy' in name:
                categories['Deployment'].append(f"{name} ({file_path})")
            elif 'Test' in name:
                categories['Testing'].append(f"{name} ({file_path})")
            elif 'Data' in name or 'Analysis' in name:
                categories['Data & Analysis'].append(f"{name} ({file_path})")
            elif 'Research' in name:
                categories['Research'].append(f"{name} ({file_path})")
            elif 'Remote' in name:
                categories['Remote Development'].append(f"{name} ({file_path})")
            elif 'Notion' in name:
                categories['Integration Services'].append(f"{name} ({file_path})")
            elif 'Base' in name or 'Abstract' in name:
                categories['Base Classes'].append(f"{name} ({file_path})")
            elif 'Improver' in name or 'Optimizer' in name:
                categories['Optimization & Improvement'].append(f"{name} ({file_path})")
            elif 'Verification' in name:
                categories['Verification'].append(f"{name} ({file_path})")
            else:
                categories['Other Agents'].append(f"{name} ({file_path})")
    
    return dict(categories)

def main():
    root_dir = '/Users/nguythe/AiCan_2.0'
    
    print("🔍 Searching for all agent classes in AiCan 2.0...")
    agents_by_file = find_all_agents(root_dir)
    
    # Count total agents
    total_agents = sum(len(agents) for agents in agents_by_file.values())
    print(f"\n📊 Found {total_agents} agent classes in {len(agents_by_file)} files\n")
    
    # Categorize agents
    categories = categorize_agents(agents_by_file)
    
    # Print categorized results
    print("=" * 80)
    print("AGENT CATEGORIES AND CLASSIFICATIONS")
    print("=" * 80)
    
    for category, agents in sorted(categories.items()):
        print(f"\n📁 {category} ({len(agents)} agents):")
        print("-" * 40)
        for agent in sorted(agents):
            print(f"  • {agent}")
    
    # Print summary statistics
    print("\n" + "=" * 80)
    print("SUMMARY STATISTICS")
    print("=" * 80)
    print(f"Total Agent Classes: {total_agents}")
    print(f"Total Files with Agents: {len(agents_by_file)}")
    print(f"Total Categories: {len(categories)}")
    
    # Find unique agent names (excluding duplicates)
    unique_agents = set()
    for file_path, agents in agents_by_file.items():
        for agent in agents:
            unique_agents.add(agent['name'])
    
    print(f"Unique Agent Names: {len(unique_agents)}")
    
    # Save results to JSON
    output_file = os.path.join(root_dir, 'agent_inventory.json')
    with open(output_file, 'w') as f:
        json.dump({
            'total_agents': total_agents,
            'unique_agents': len(unique_agents),
            'agents_by_file': agents_by_file,
            'categories': categories
        }, f, indent=2)
    
    print(f"\n💾 Results saved to: {output_file}")
    
    # Print top files with most agents
    print("\n" + "=" * 80)
    print("TOP FILES BY AGENT COUNT")
    print("=" * 80)
    
    sorted_files = sorted(agents_by_file.items(), key=lambda x: len(x[1]), reverse=True)[:10]
    for file_path, agents in sorted_files:
        print(f"{len(agents):3d} agents: {file_path}")

if __name__ == "__main__":
    main()