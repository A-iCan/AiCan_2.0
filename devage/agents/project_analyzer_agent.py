#!/usr/bin/env python3
'''Project Analyzer Agent - Autonomous project structure analyzer'''
from pathlib import Path
import json, subprocess
from collections import defaultdict

class ProjectAnalyzer:
    def __init__(self):
        self.root = Path.home()/'DevAge'
        self.report = defaultdict(list)
        
    def analyze(self):
        # Agents
        agents = list(self.root.glob('**/*agent*.py'))
        self.report['agents'] = [{'path':str(a.relative_to(self.root)),'lines':len(a.read_text().splitlines())} for a in agents if '.venv' not in str(a)]
        
        # Tools
        tools = list((self.root/'s23g/tools').glob('*.py'))
        self.report['tools'] = [str(t.relative_to(self.root)) for t in tools]
        
        # Coordination
        coord = list((self.root/'s23g/coordination').glob('*.json'))
        self.report['coordination_files'] = len(coord)
        
        # Outcome locks
        outcomes = list((self.root/'s23g/outcomes').glob('*.json'))
        self.report['outcome_locks'] = len(outcomes)
        
        # Social media agents
        fb_agents = [a for a in agents if 'fb' in str(a).lower() or 'ig' in str(a).lower() or 'social' in str(a).lower()]
        self.report['social_media'] = [str(a.relative_to(self.root)) for a in fb_agents if '.venv' not in str(a)]
        
        return self.report
    
    def save_report(self):
        report_file = self.root/'s23g/PROJECT_STRUCTURE_REPORT.json'
        report_file.write_text(json.dumps(self.report, indent=2))
        return report_file

if __name__ == '__main__':
    analyzer = ProjectAnalyzer()
    report = analyzer.analyze()
    path = analyzer.save_report()
    print(f'✅ Project analyzed: {path}')
    print(f'Agents: {len(report["agents"])}')
    print(f'Tools: {len(report["tools"])}')
    print(f'Social: {len(report["social_media"])}')
