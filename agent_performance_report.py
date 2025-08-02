#!/usr/bin/env python3
"""
AiCan 2.0 Agent Performance Report Generator
Analyzes agent performance metrics and generates comprehensive reports
"""

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict, Counter
import statistics
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

class AgentPerformanceAnalyzer:
    def __init__(self):
        self.log_file = "autonomous_agents_simple.log"
        self.tu_status_file = "/Users/nguythe/AgentsToolkitProjects/[A]iCan/tu_health_status.json"
        self.agents = {
            "ResearchAgent": {"interval": 300, "tasks": []},
            "OptimizationAgent": {"interval": 600, "tasks": []},
            "MonitoringAgent": {"interval": 60, "tasks": []},
            "SecurityAgent": {"interval": 120, "tasks": []},
            "CoordinationAgent": {"interval": 180, "tasks": []}
        }
        self.system_metrics = []
        self.violations = []
        self.warnings = []
        
    def analyze_logs(self):
        """Parse and analyze agent logs"""
        if not Path(self.log_file).exists():
            return None
            
        with open(self.log_file, 'r') as f:
            lines = f.readlines()
        
        for line in lines:
            self._parse_log_line(line.strip())
        
        return self._generate_report()
    
    def _parse_log_line(self, line):
        """Parse individual log line"""
        # Extract timestamp and message
        pattern = r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),\d+ - .* - (INFO|WARNING|ERROR) - (.+)'
        match = re.match(pattern, line)
        
        if not match:
            return
            
        timestamp = datetime.strptime(match.group(1), "%Y-%m-%d %H:%M:%S")
        level = match.group(2)
        message = match.group(3)
        
        # Track agent activities
        for agent_name in self.agents.keys():
            if agent_name in message:
                self.agents[agent_name]["tasks"].append({
                    "timestamp": timestamp,
                    "message": message,
                    "level": level
                })
        
        # Track system metrics
        if "MonitoringAgent:" in message and "Memory" in message:
            metric_match = re.search(r'Memory (\d+\.?\d*)%, CPU (\d+\.?\d*)%, Processes (\d+)', message)
            if metric_match:
                self.system_metrics.append({
                    "timestamp": timestamp,
                    "memory": float(metric_match.group(1)),
                    "cpu": float(metric_match.group(2)),
                    "processes": int(metric_match.group(3))
                })
        
        # Track violations and warnings
        if "violation" in message.lower():
            self.violations.append({"timestamp": timestamp, "message": message})
        
        if level == "WARNING":
            self.warnings.append({"timestamp": timestamp, "message": message})
    
    def _calculate_agent_metrics(self, agent_name):
        """Calculate performance metrics for an agent"""
        tasks = self.agents[agent_name]["tasks"]
        
        if len(tasks) < 2:
            return None
        
        # Calculate task intervals
        intervals = []
        for i in range(1, len(tasks)):
            interval = (tasks[i]["timestamp"] - tasks[i-1]["timestamp"]).total_seconds()
            intervals.append(interval)
        
        expected_interval = self.agents[agent_name]["interval"]
        
        return {
            "total_tasks": len(tasks),
            "avg_interval": statistics.mean(intervals) if intervals else 0,
            "min_interval": min(intervals) if intervals else 0,
            "max_interval": max(intervals) if intervals else 0,
            "expected_interval": expected_interval,
            "interval_variance": statistics.stdev(intervals) if len(intervals) > 1 else 0,
            "performance_score": min(100, (expected_interval / statistics.mean(intervals) * 100)) if intervals else 0,
            "uptime": (tasks[-1]["timestamp"] - tasks[0]["timestamp"]).total_seconds() / 3600
        }
    
    def _analyze_system_health(self):
        """Analyze overall system health"""
        if not self.system_metrics:
            return None
        
        memory_values = [m["memory"] for m in self.system_metrics]
        cpu_values = [m["cpu"] for m in self.system_metrics]
        
        return {
            "avg_memory": statistics.mean(memory_values),
            "max_memory": max(memory_values),
            "min_memory": min(memory_values),
            "memory_stability": statistics.stdev(memory_values) if len(memory_values) > 1 else 0,
            "avg_cpu": statistics.mean(cpu_values),
            "max_cpu": max(cpu_values),
            "min_cpu": min(cpu_values),
            "cpu_stability": statistics.stdev(cpu_values) if len(cpu_values) > 1 else 0,
            "high_memory_incidents": sum(1 for m in memory_values if m > 85),
            "high_cpu_incidents": sum(1 for c in cpu_values if c > 90)
        }
    
    def _generate_report(self):
        """Generate comprehensive performance report"""
        report = {
            "generated_at": datetime.now().isoformat(),
            "analysis_period": self._get_analysis_period(),
            "agent_performance": {},
            "system_health": self._analyze_system_health(),
            "violations": len(self.violations),
            "warnings": len(self.warnings),
            "recommendations": []
        }
        
        # Analyze each agent
        for agent_name in self.agents.keys():
            metrics = self._calculate_agent_metrics(agent_name)
            if metrics:
                report["agent_performance"][agent_name] = metrics
        
        # Generate recommendations
        report["recommendations"] = self._generate_recommendations(report)
        
        return report
    
    def _get_analysis_period(self):
        """Get the time period covered by the analysis"""
        all_timestamps = []
        
        for agent_data in self.agents.values():
            if agent_data["tasks"]:
                all_timestamps.extend([t["timestamp"] for t in agent_data["tasks"]])
        
        if all_timestamps:
            return {
                "start": min(all_timestamps).isoformat(),
                "end": max(all_timestamps).isoformat(),
                "duration_hours": (max(all_timestamps) - min(all_timestamps)).total_seconds() / 3600
            }
        
        return None
    
    def _generate_recommendations(self, report):
        """Generate actionable recommendations"""
        recommendations = []
        
        # Memory recommendations
        if report["system_health"]:
            if report["system_health"]["avg_memory"] > 80:
                recommendations.append({
                    "type": "memory",
                    "priority": "high",
                    "message": "Average memory usage is high. Consider implementing more aggressive garbage collection or reducing agent task frequency."
                })
            
            if report["system_health"]["high_memory_incidents"] > 5:
                recommendations.append({
                    "type": "memory",
                    "priority": "critical",
                    "message": f"Detected {report['system_health']['high_memory_incidents']} high memory incidents. Immediate optimization required."
                })
        
        # Agent performance recommendations
        for agent_name, metrics in report["agent_performance"].items():
            if metrics["performance_score"] < 80:
                recommendations.append({
                    "type": "performance",
                    "priority": "medium",
                    "message": f"{agent_name} performance score is {metrics['performance_score']:.1f}%. Consider optimizing task execution."
                })
        
        # Security recommendations
        if report["violations"] > 0:
            recommendations.append({
                "type": "security",
                "priority": "high",
                "message": f"Detected {report['violations']} security violations. Review security agent logs immediately."
            })
        
        return recommendations
    
    def generate_visualizations(self, report):
        """Generate performance visualization charts"""
        # Create figure with subplots
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('AiCan 2.0 Agent Performance Report', fontsize=16)
        
        # 1. Agent Performance Scores
        if report["agent_performance"]:
            agents = list(report["agent_performance"].keys())
            scores = [report["agent_performance"][a]["performance_score"] for a in agents]
            
            ax1 = axes[0, 0]
            bars = ax1.bar([a.replace('Agent', '') for a in agents], scores)
            ax1.set_title('Agent Performance Scores')
            ax1.set_ylabel('Performance Score (%)')
            ax1.set_ylim(0, 110)
            
            # Color bars based on performance
            for bar, score in zip(bars, scores):
                if score >= 90:
                    bar.set_color('green')
                elif score >= 70:
                    bar.set_color('orange')
                else:
                    bar.set_color('red')
        
        # 2. System Resource Usage Over Time
        if self.system_metrics:
            ax2 = axes[0, 1]
            times = [m["timestamp"] for m in self.system_metrics]
            memory = [m["memory"] for m in self.system_metrics]
            cpu = [m["cpu"] for m in self.system_metrics]
            
            ax2.plot(times, memory, label='Memory %', color='blue')
            ax2.plot(times, cpu, label='CPU %', color='red')
            ax2.set_title('System Resource Usage')
            ax2.set_ylabel('Usage (%)')
            ax2.legend()
            ax2.tick_params(axis='x', rotation=45)
        
        # 3. Task Distribution
        if report["agent_performance"]:
            ax3 = axes[1, 0]
            task_counts = [report["agent_performance"][a]["total_tasks"] for a in agents]
            
            ax3.pie(task_counts, labels=[a.replace('Agent', '') for a in agents], autopct='%1.1f%%')
            ax3.set_title('Task Distribution by Agent')
        
        # 4. Warnings and Violations
        ax4 = axes[1, 1]
        categories = ['Violations', 'Warnings', 'Normal']
        counts = [
            report["violations"],
            report["warnings"],
            sum(report["agent_performance"][a]["total_tasks"] for a in report["agent_performance"]) - report["violations"] - report["warnings"]
        ]
        
        colors = ['red', 'orange', 'green']
        ax4.bar(categories, counts, color=colors)
        ax4.set_title('System Health Indicators')
        ax4.set_ylabel('Count')
        
        plt.tight_layout()
        
        # Save the figure
        plt.savefig('agent_performance_report.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        return 'agent_performance_report.png'

def generate_performance_report():
    """Generate and save performance report"""
    analyzer = AgentPerformanceAnalyzer()
    report = analyzer.analyze_logs()
    
    if not report:
        print("❌ No log data available for analysis")
        return None
    
    # Save JSON report
    with open('agent_performance_report.json', 'w') as f:
        json.dump(report, f, indent=2)
    
    # Generate visualizations
    chart_file = analyzer.generate_visualizations(report)
    
    # Generate markdown report
    markdown_report = f"""# AiCan 2.0 Agent Performance Report

Generated: {report['generated_at']}

## Executive Summary

- **Analysis Period**: {report['analysis_period']['duration_hours']:.2f} hours
- **Total Violations**: {report['violations']}
- **Total Warnings**: {report['warnings']}
- **Overall System Health**: {'⚠️ Needs Attention' if report['system_health']['avg_memory'] > 80 else '✅ Good'}

## Agent Performance

| Agent | Tasks | Avg Interval | Performance Score |
|-------|-------|--------------|-------------------|
"""
    
    for agent, metrics in report['agent_performance'].items():
        markdown_report += f"| {agent} | {metrics['total_tasks']} | {metrics['avg_interval']:.1f}s | {metrics['performance_score']:.1f}% |\n"
    
    markdown_report += f"""

## System Health Metrics

- **Average Memory Usage**: {report['system_health']['avg_memory']:.1f}%
- **Peak Memory Usage**: {report['system_health']['max_memory']:.1f}%
- **Average CPU Usage**: {report['system_health']['avg_cpu']:.1f}%
- **Peak CPU Usage**: {report['system_health']['max_cpu']:.1f}%
- **High Memory Incidents**: {report['system_health']['high_memory_incidents']}
- **High CPU Incidents**: {report['system_health']['high_cpu_incidents']}

## Recommendations

"""
    
    for rec in report['recommendations']:
        priority_emoji = {'critical': '🔴', 'high': '🟡', 'medium': '🟢'}.get(rec['priority'], '⚪')
        markdown_report += f"- {priority_emoji} **{rec['type'].title()}**: {rec['message']}\n"
    
    markdown_report += f"""

## Visualizations

![Performance Charts](agent_performance_report.png)

---

*Report generated automatically by AiCan 2.0 Performance Analyzer*
"""
    
    # Save markdown report
    with open('agent_performance_report.md', 'w') as f:
        f.write(markdown_report)
    
    print("✅ Performance report generated successfully!")
    print("   - JSON: agent_performance_report.json")
    print("   - Markdown: agent_performance_report.md")
    print("   - Charts: agent_performance_report.png")
    
    return report

if __name__ == "__main__":
    generate_performance_report()