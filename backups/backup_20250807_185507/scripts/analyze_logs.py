#!/usr/bin/env python3
"""Log analyzer for production monitoring"""

import re
import json
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

class LogAnalyzer:
    def __init__(self):
        self.log_dir = Path("/Users/nguythe/AiCan_2.0/logs")
        
    def analyze_errors(self, hours=24):
        """Analyze error patterns in recent logs"""
        error_pattern = re.compile(r'ERROR|CRITICAL|Exception|Failed')
        errors = Counter()
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        for log_file in self.log_dir.rglob("*.log"):
            try:
                with open(log_file, 'r') as f:
                    for line in f:
                        if error_pattern.search(line):
                            # Extract error type
                            if 'ERROR' in line:
                                errors['ERROR'] += 1
                            elif 'CRITICAL' in line:
                                errors['CRITICAL'] += 1
                            elif 'Exception' in line:
                                errors['Exception'] += 1
                            elif 'Failed' in line:
                                errors['Failed'] += 1
            except:
                pass
        
        return dict(errors)
    
    def analyze_performance(self):
        """Analyze performance metrics from logs"""
        response_times = []
        
        for log_file in self.log_dir.glob("performance/*.log"):
            try:
                with open(log_file, 'r') as f:
                    for line in f:
                        # Look for response time patterns
                        match = re.search(r'response_time[:\s]+(\d+\.?\d*)', line)
                        if match:
                            response_times.append(float(match.group(1)))
            except:
                pass
        
        if response_times:
            return {
                "avg_response_time": sum(response_times) / len(response_times),
                "max_response_time": max(response_times),
                "min_response_time": min(response_times),
                "total_requests": len(response_times)
            }
        return {}
    
    def generate_report(self):
        """Generate analysis report"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "error_analysis": self.analyze_errors(),
            "performance_metrics": self.analyze_performance()
        }
        
        # Save report
        report_file = self.log_dir.parent / "reports" / f"log_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        report_file.parent.mkdir(exist_ok=True)
        
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"Analysis report saved: {report_file}")
        return report

if __name__ == "__main__":
    analyzer = LogAnalyzer()
    report = analyzer.generate_report()
    print(json.dumps(report, indent=2))
