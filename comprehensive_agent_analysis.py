#!/usr/bin/env python3
"""
Comprehensive Agent Analysis and Optimization
Identifies all agents, evaluates performance, detects overlaps, and removes underperforming duplicates
"""

import ast
import os
import sys
import json
import logging
import re
from pathlib import Path
from typing import Dict, List, Any, Set, Tuple, Optional
from dataclasses import dataclass, field
from collections import defaultdict
import importlib.util

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class AgentInfo:
    """Information about an agent"""
    name: str
    file_path: str
    primary_function: str
    classes: List[str]
    functions: List[str]
    dependencies: List[str]
    lines_of_code: int
    complexity_score: float
    performance_metrics: Dict[str, Any] = field(default_factory=dict)
    functionality_overlap: List[str] = field(default_factory=list)
    is_backup: bool = False
    is_deprecated: bool = False

class AgentAnalyzer:
    """Comprehensive agent analysis system"""
    
    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path)
        self.agents: Dict[str, AgentInfo] = {}
        self.overlapping_groups: List[List[str]] = []
        self.removal_candidates: List[str] = []
        
    def discover_agents(self) -> Dict[str, AgentInfo]:
        """Discover all agents in the repository"""
        logger.info("🔍 Discovering agents in repository...")
        
        agent_files = []
        
        # Find all Python files that contain agent logic
        patterns = [
            "**/agents/**/*.py",
            "**/*agent*.py",
            "**/autonomous*.py",
            "**/orchestr*.py"
        ]
        
        for pattern in patterns:
            agent_files.extend(self.repo_path.glob(pattern))
        
        # Remove duplicates and filter
        unique_files = set(agent_files)
        
        for file_path in unique_files:
            if self._should_analyze_file(file_path):
                agent_info = self._analyze_agent_file(file_path)
                if agent_info:
                    self.agents[agent_info.name] = agent_info
        
        logger.info(f"📊 Discovered {len(self.agents)} agents")
        return self.agents
    
    def _should_analyze_file(self, file_path: Path) -> bool:
        """Check if file should be analyzed"""
        file_str = str(file_path)
        
        # Skip certain files
        skip_patterns = [
            "__pycache__",
            ".git",
            "test_",
            "_test",
            "tests/",
            ".pyc"
        ]
        
        for pattern in skip_patterns:
            if pattern in file_str:
                return False
        
        # Must be a Python file
        if not file_path.suffix == ".py":
            return False
        
        # Must contain agent-like content
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                agent_indicators = [
                    "class.*Agent",
                    "def.*agent",
                    "Agent.*class",
                    "orchestrat",
                    "autonomous",
                    "coordinator"
                ]
                
                for indicator in agent_indicators:
                    if re.search(indicator, content, re.IGNORECASE):
                        return True
        except Exception as e:
            logger.warning(f"Could not read {file_path}: {e}")
        
        return False
    
    def _analyze_agent_file(self, file_path: Path) -> Optional[AgentInfo]:
        """Analyze a single agent file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Parse AST
            tree = ast.parse(content)
            
            # Extract information
            classes = self._extract_classes(tree)
            functions = self._extract_functions(tree)
            dependencies = self._extract_imports(tree)
            
            # Determine primary function
            primary_function = self._determine_primary_function(content, classes, functions)
            
            # Calculate metrics
            lines_of_code = len(content.split('\n'))
            complexity_score = self._calculate_complexity(tree)
            
            # Check if backup/deprecated
            is_backup = "backup" in str(file_path).lower() or "old" in str(file_path).lower()
            is_deprecated = "deprecated" in content.lower() or "legacy" in content.lower()
            
            agent_name = self._extract_agent_name(file_path, classes)
            
            return AgentInfo(
                name=agent_name,
                file_path=str(file_path),
                primary_function=primary_function,
                classes=classes,
                functions=functions,
                dependencies=dependencies,
                lines_of_code=lines_of_code,
                complexity_score=complexity_score,
                is_backup=is_backup,
                is_deprecated=is_deprecated
            )
            
        except Exception as e:
            logger.error(f"Error analyzing {file_path}: {e}")
            return None
    
    def _extract_classes(self, tree: ast.AST) -> List[str]:
        """Extract class names from AST"""
        classes = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                classes.append(node.name)
        return classes
    
    def _extract_functions(self, tree: ast.AST) -> List[str]:
        """Extract function names from AST"""
        functions = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                functions.append(node.name)
        return functions
    
    def _extract_imports(self, tree: ast.AST) -> List[str]:
        """Extract import statements from AST"""
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                for alias in node.names:
                    imports.append(f"{module}.{alias.name}")
        return imports
    
    def _determine_primary_function(self, content: str, classes: List[str], functions: List[str]) -> str:
        """Determine the primary function of the agent"""
        content_lower = content.lower()
        
        # Function mappings
        function_keywords = {
            "code_analysis": ["code", "analysis", "ast", "syntax", "quality"],
            "code_improvement": ["improve", "enhance", "refactor", "optimize"],
            "security": ["security", "vulnerability", "safe", "audit"],
            "monitoring": ["monitor", "watch", "track", "observe"],
            "orchestration": ["orchestrat", "coordinate", "manage", "control"],
            "deployment": ["deploy", "install", "setup", "launch"],
            "email": ["email", "mail", "message", "notification"],
            "workflow": ["workflow", "task", "process", "pipeline"],
            "data": ["data", "database", "storage", "persistence"],
            "api": ["api", "endpoint", "server", "service"],
            "testing": ["test", "validate", "verify", "check"],
            "backup": ["backup", "restore", "recovery"],
            "tu_agent": ["tu_agent", "notion", "supervision"]
        }
        
        scores = defaultdict(int)
        
        # Score based on content
        for function_type, keywords in function_keywords.items():
            for keyword in keywords:
                scores[function_type] += content_lower.count(keyword)
        
        # Score based on class names
        for class_name in classes:
            class_lower = class_name.lower()
            for function_type, keywords in function_keywords.items():
                for keyword in keywords:
                    if keyword in class_lower:
                        scores[function_type] += 5
        
        # Score based on file path
        for function_type, keywords in function_keywords.items():
            for keyword in keywords:
                if keyword in content_lower:
                    scores[function_type] += 1
        
        # Return highest scoring function
        if scores:
            return max(scores.items(), key=lambda x: x[1])[0]
        
        return "general"
    
    def _calculate_complexity(self, tree: ast.AST) -> float:
        """Calculate complexity score for the agent"""
        complexity = 0
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.If, ast.While, ast.For)):
                complexity += 1
            elif isinstance(node, ast.Try):
                complexity += 1
            elif isinstance(node, ast.ExceptHandler):
                complexity += 1
            elif isinstance(node, ast.With):
                complexity += 1
        
        return complexity
    
    def _extract_agent_name(self, file_path: Path, classes: List[str]) -> str:
        """Extract meaningful agent name"""
        # Try to find main agent class
        agent_classes = [cls for cls in classes if "agent" in cls.lower()]
        if agent_classes:
            return agent_classes[0]
        
        # Fall back to filename
        name = file_path.stem
        name = re.sub(r'[_-]', ' ', name)
        return name.title().replace(' ', '')
    
    def detect_overlaps(self) -> List[List[str]]:
        """Detect overlapping functionality between agents"""
        logger.info("🔄 Detecting functional overlaps...")
        
        # Group agents by primary function
        function_groups = defaultdict(list)
        for name, agent in self.agents.items():
            function_groups[agent.primary_function].append(name)
        
        overlapping_groups = []
        
        # Check for groups with multiple agents
        for function_type, agent_names in function_groups.items():
            if len(agent_names) > 1:
                overlapping_groups.append(agent_names)
                logger.info(f"🔄 Found {len(agent_names)} agents with {function_type} functionality: {agent_names}")
        
        # Check for similar class/function names
        similarity_groups = defaultdict(list)
        for name, agent in self.agents.items():
            # Create signature from classes and functions
            signature = set(agent.classes + agent.functions)
            signature_key = tuple(sorted(signature))
            similarity_groups[signature_key].append(name)
        
        for signature, agent_names in similarity_groups.items():
            if len(agent_names) > 1:
                if agent_names not in overlapping_groups:
                    overlapping_groups.append(agent_names)
                    logger.info(f"🔄 Found agents with similar signatures: {agent_names}")
        
        self.overlapping_groups = overlapping_groups
        return overlapping_groups
    
    def evaluate_performance(self) -> Dict[str, Dict[str, Any]]:
        """Evaluate performance of each agent"""
        logger.info("📈 Evaluating agent performance...")
        
        performance_results = {}
        
        for name, agent in self.agents.items():
            score = self._calculate_performance_score(agent)
            
            performance_results[name] = {
                "overall_score": score,
                "complexity_penalty": max(0, agent.complexity_score - 50) * 0.1,
                "size_penalty": max(0, agent.lines_of_code - 1000) * 0.0001,
                "backup_penalty": 50 if agent.is_backup else 0,
                "deprecated_penalty": 75 if agent.is_deprecated else 0,
                "functionality_breadth": len(set(agent.functions)),
                "maintainability": 100 - min(agent.complexity_score * 0.5, 50)
            }
            
            agent.performance_metrics = performance_results[name]
        
        return performance_results
    
    def _calculate_performance_score(self, agent: AgentInfo) -> float:
        """Calculate performance score for an agent"""
        base_score = 100.0
        
        # Penalize backups and deprecated
        if agent.is_backup:
            base_score -= 50
        if agent.is_deprecated:
            base_score -= 75
        
        # Penalize high complexity
        complexity_penalty = max(0, agent.complexity_score - 50) * 0.5
        base_score -= complexity_penalty
        
        # Penalize very large files (maintenance burden)
        if agent.lines_of_code > 2000:
            size_penalty = (agent.lines_of_code - 2000) * 0.01
            base_score -= size_penalty
        
        # Bonus for focused functionality
        if len(agent.functions) > 0:
            focus_bonus = min(10, 100 / len(agent.functions))
            base_score += focus_bonus
        
        return max(0, base_score)
    
    def identify_removal_candidates(self) -> List[str]:
        """Identify agents that should be removed"""
        logger.info("🎯 Identifying removal candidates...")
        
        removal_candidates = []
        
        # Remove backup files
        for name, agent in self.agents.items():
            if agent.is_backup or agent.is_deprecated:
                removal_candidates.append(name)
                logger.info(f"🗑️  Marked for removal (backup/deprecated): {name}")
        
        # In overlapping groups, keep only the best performing
        for group in self.overlapping_groups:
            if len(group) > 1:
                # Sort by performance score
                group_agents = [(name, self.agents[name]) for name in group]
                group_agents.sort(key=lambda x: x[1].performance_metrics.get("overall_score", 0), reverse=True)
                
                # Keep the best, mark others for removal
                best_agent = group_agents[0][0]
                for name, agent in group_agents[1:]:
                    if name not in removal_candidates:
                        removal_candidates.append(name)
                        logger.info(f"🗑️  Marked for removal (inferior overlap): {name} (kept: {best_agent})")
        
        # Remove agents with very poor performance
        for name, agent in self.agents.items():
            if agent.performance_metrics.get("overall_score", 0) < 20:
                if name not in removal_candidates:
                    removal_candidates.append(name)
                    logger.info(f"🗑️  Marked for removal (poor performance): {name}")
        
        self.removal_candidates = removal_candidates
        return removal_candidates
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive analysis report"""
        report = {
            "analysis_summary": {
                "total_agents": len(self.agents),
                "overlapping_groups": len(self.overlapping_groups),
                "removal_candidates": len(self.removal_candidates),
                "agents_to_keep": len(self.agents) - len(self.removal_candidates)
            },
            "agents": {},
            "overlapping_groups": self.overlapping_groups,
            "removal_candidates": self.removal_candidates,
            "recommendations": []
        }
        
        # Add detailed agent information
        for name, agent in self.agents.items():
            report["agents"][name] = {
                "file_path": agent.file_path,
                "primary_function": agent.primary_function,
                "classes": agent.classes,
                "lines_of_code": agent.lines_of_code,
                "complexity_score": agent.complexity_score,
                "performance_metrics": agent.performance_metrics,
                "is_backup": agent.is_backup,
                "is_deprecated": agent.is_deprecated,
                "status": "REMOVE" if name in self.removal_candidates else "KEEP"
            }
        
        # Generate recommendations
        recommendations = []
        
        if self.removal_candidates:
            recommendations.append(f"Remove {len(self.removal_candidates)} redundant/underperforming agents")
        
        if self.overlapping_groups:
            recommendations.append(f"Consolidate {len(self.overlapping_groups)} groups of overlapping agents")
        
        # Function distribution analysis
        function_counts = defaultdict(int)
        for agent in self.agents.values():
            function_counts[agent.primary_function] += 1
        
        for function_type, count in function_counts.items():
            if count > 3:
                recommendations.append(f"Consider consolidating {count} {function_type} agents")
        
        report["recommendations"] = recommendations
        
        return report
    
    def execute_removals(self, confirm: bool = False) -> List[str]:
        """Execute the removal of identified agents"""
        if not confirm:
            logger.warning("⚠️  Dry run mode - no files will be actually removed")
            return self.removal_candidates
        
        removed = []
        for agent_name in self.removal_candidates:
            if agent_name in self.agents:
                file_path = Path(self.agents[agent_name].file_path)
                try:
                    if file_path.exists():
                        # Create backup first
                        backup_path = file_path.with_suffix(f"{file_path.suffix}.removed_backup")
                        file_path.rename(backup_path)
                        removed.append(agent_name)
                        logger.info(f"🗑️  Removed: {file_path} (backup: {backup_path})")
                except Exception as e:
                    logger.error(f"❌ Failed to remove {file_path}: {e}")
        
        return removed

def main():
    """Main analysis function"""
    analyzer = AgentAnalyzer("/home/runner/work/AiCan_2.0/AiCan_2.0")
    
    # Step 1: Discover all agents
    agents = analyzer.discover_agents()
    
    # Step 2: Detect overlaps
    overlaps = analyzer.detect_overlaps()
    
    # Step 3: Evaluate performance
    performance = analyzer.evaluate_performance()
    
    # Step 4: Identify removal candidates
    removal_candidates = analyzer.identify_removal_candidates()
    
    # Step 5: Generate report
    report = analyzer.generate_report()
    
    # Save report
    with open("agent_analysis_report.json", "w") as f:
        json.dump(report, f, indent=2)
    
    # Generate markdown report
    markdown_report = f"""# Agent Analysis Report
    
## Summary
- **Total Agents Found**: {report['analysis_summary']['total_agents']}
- **Overlapping Groups**: {report['analysis_summary']['overlapping_groups']}
- **Removal Candidates**: {report['analysis_summary']['removal_candidates']}
- **Agents to Keep**: {report['analysis_summary']['agents_to_keep']}

## Agents to Remove
"""
    
    for candidate in removal_candidates:
        agent = agents[candidate]
        reason = "Backup/Deprecated" if agent.is_backup or agent.is_deprecated else "Poor Performance/Overlap"
        markdown_report += f"- **{candidate}** ({agent.file_path}) - Reason: {reason}\n"
    
    markdown_report += f"""

## Overlapping Groups
"""
    
    for i, group in enumerate(overlaps, 1):
        markdown_report += f"### Group {i}\n"
        for agent_name in group:
            agent = agents[agent_name]
            status = "🗑️ REMOVE" if agent_name in removal_candidates else "✅ KEEP"
            markdown_report += f"- {status} **{agent_name}** - {agent.primary_function} ({agent.performance_metrics.get('overall_score', 0):.1f} score)\n"
    
    markdown_report += f"""

## Recommendations
"""
    
    for rec in report['recommendations']:
        markdown_report += f"- {rec}\n"
    
    with open("agent_analysis_report.md", "w") as f:
        f.write(markdown_report)
    
    print("✅ Analysis complete!")
    print(f"📊 Found {len(agents)} agents")
    print(f"🔄 Found {len(overlaps)} overlapping groups")
    print(f"🗑️  Identified {len(removal_candidates)} agents for removal")
    print("📄 Reports saved: agent_analysis_report.json, agent_analysis_report.md")
    
    return report

if __name__ == "__main__":
    main()