#!/usr/bin/env python3
"""
Agent Validator - Ensures cloud agents and repository agents are synchronized
"""

import os
import sys
import json
import yaml
from pathlib import Path
from typing import Dict, List, Set

class AgentValidator:
    def __init__(self):
        self.home = Path.home()
        self.cloud_agents_dir = self.home / ".claude/agents"
        self.repo_root = self.home / "AiCan_2.0"
        self.registry_path = self.home / ".claude/agent-registry.yaml"
        
    def get_cloud_agents(self) -> Set[str]:
        """Get all cloud agent definitions"""
        agents = set()
        if self.cloud_agents_dir.exists():
            for agent_file in self.cloud_agents_dir.glob("*.md"):
                agents.add(agent_file.stem)
        return agents
    
    def get_repository_apps(self) -> Dict[str, str]:
        """Get all repository applications"""
        apps = {}
        
        # Check for Next.js apps (package.json)
        for package_file in self.repo_root.rglob("package.json"):
            if "node_modules" not in str(package_file):
                try:
                    with open(package_file) as f:
                        data = json.load(f)
                        name = data.get("name", package_file.parent.name)
                        apps[name] = str(package_file.parent)
                except:
                    pass
        
        # Check for Python apps (pyproject.toml or setup.py)
        for py_file in self.repo_root.rglob("pyproject.toml"):
            apps[py_file.parent.name] = str(py_file.parent)
            
        return apps
    
    def find_karaoke_related(self) -> Dict[str, List[str]]:
        """Find all karaoke-related files and agents"""
        results = {
            "cloud_agents": [],
            "repo_apps": [],
            "files": []
        }
        
        # Cloud agents
        if self.cloud_agents_dir.exists():
            for agent_file in self.cloud_agents_dir.glob("*karaoke*.md"):
                results["cloud_agents"].append(str(agent_file))
        
        # Repository apps
        apps = self.get_repository_apps()
        for name, path in apps.items():
            if "karaoke" in name.lower() or "aikara" in name.lower():
                results["repo_apps"].append(f"{name} -> {path}")
        
        # Other files
        for pattern in ["*karaoke*", "*aikara*"]:
            for file in self.repo_root.rglob(pattern):
                if not any(skip in str(file) for skip in ["node_modules", ".git", "__pycache__"]):
                    results["files"].append(str(file))
        
        return results
    
    def validate_consistency(self) -> Dict[str, any]:
        """Validate agent consistency across cloud and repository"""
        cloud_agents = self.get_cloud_agents()
        repo_apps = self.get_repository_apps()
        
        # Find orphaned cloud agents
        orphaned = []
        for agent in cloud_agents:
            # Check if agent name matches any repo app
            matched = False
            for app_name in repo_apps:
                if agent.replace("-", "_") in app_name.replace("-", "_") or \
                   app_name.replace("-", "_") in agent.replace("-", "_"):
                    matched = True
                    break
            if not matched:
                orphaned.append(agent)
        
        # Find karaoke-specific issues
        karaoke_data = self.find_karaoke_related()
        
        return {
            "cloud_agents": list(cloud_agents),
            "repo_apps": list(repo_apps.keys()),
            "orphaned_agents": orphaned,
            "karaoke_cloud_agents": karaoke_data["cloud_agents"],
            "karaoke_repo_apps": karaoke_data["repo_apps"],
            "synchronized": len(orphaned) == 0,
            "karaoke_count": {
                "cloud_agents": len(karaoke_data["cloud_agents"]),
                "repo_apps": len(karaoke_data["repo_apps"]),
                "total_files": len(karaoke_data["files"])
            }
        }
    
    def cleanup_orphaned_agents(self, dry_run=True):
        """Remove orphaned cloud agents"""
        result = self.validate_consistency()
        removed = []
        
        for agent in result["orphaned_agents"]:
            agent_file = self.cloud_agents_dir / f"{agent}.md"
            if agent_file.exists():
                if dry_run:
                    print(f"[DRY RUN] Would remove: {agent_file}")
                else:
                    agent_file.unlink()
                    print(f"Removed: {agent_file}")
                removed.append(str(agent_file))
        
        # Also remove karaoke agents if we have unified aikara
        has_aikara = any("aikara" in app for app in result["repo_apps"])
        if has_aikara:
            for karaoke_agent in result["karaoke_cloud_agents"]:
                if "aikara" not in karaoke_agent:
                    if dry_run:
                        print(f"[DRY RUN] Would remove karaoke agent: {karaoke_agent}")
                    else:
                        Path(karaoke_agent).unlink()
                        print(f"Removed karaoke agent: {karaoke_agent}")
                    removed.append(karaoke_agent)
        
        return removed

def main():
    validator = AgentValidator()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--check":
            result = validator.validate_consistency()
            print(json.dumps(result, indent=2))
            sys.exit(0 if result["synchronized"] else 1)
            
        elif sys.argv[1] == "--cleanup":
            removed = validator.cleanup_orphaned_agents(dry_run=False)
            print(f"\nRemoved {len(removed)} orphaned agents")
            
        elif sys.argv[1] == "--dry-run":
            removed = validator.cleanup_orphaned_agents(dry_run=True)
            print(f"\nWould remove {len(removed)} orphaned agents")
            
    else:
        # Default: show validation report
        result = validator.validate_consistency()
        
        print("=" * 60)
        print("AGENT VALIDATION REPORT")
        print("=" * 60)
        print(f"\nCloud Agents: {len(result['cloud_agents'])}")
        for agent in result['cloud_agents']:
            print(f"  - {agent}")
            
        print(f"\nRepository Apps: {len(result['repo_apps'])}")
        for app in result['repo_apps']:
            print(f"  - {app}")
            
        if result['orphaned_agents']:
            print(f"\n❌ Orphaned Cloud Agents: {len(result['orphaned_agents'])}")
            for agent in result['orphaned_agents']:
                print(f"  - {agent}")
        else:
            print("\n✅ No orphaned cloud agents")
            
        print(f"\n📊 Karaoke-specific Summary:")
        print(f"  - Cloud agents with 'karaoke': {result['karaoke_count']['cloud_agents']}")
        print(f"  - Repo apps with 'karaoke/aikara': {result['karaoke_count']['repo_apps']}")
        print(f"  - Total karaoke-related files: {result['karaoke_count']['total_files']}")
        
        if result['karaoke_count']['cloud_agents'] > 0 and result['karaoke_count']['repo_apps'] == 1:
            print("\n⚠️  WARNING: Multiple karaoke cloud agents but only one repo app!")
            print("   Run with --cleanup to remove orphaned agents")
        
        print("\n" + "=" * 60)
        print(f"Synchronized: {'✅ YES' if result['synchronized'] else '❌ NO'}")

if __name__ == "__main__":
    main()