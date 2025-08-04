#!/usr/bin/env python3
"""
Email Draft Manager - Automated cleanup and organization
"""

import json
import os
from pathlib import Path
from datetime import datetime, timedelta
import shutil

class EmailDraftManager:
    def __init__(self):
        self.drafts_dir = Path("/Users/nguythe/AiCan_2.0/data/email_drafts")
        self.archive_dir = Path("/Users/nguythe/AiCan_2.0/data/email_drafts/archive")
        self.archive_dir.mkdir(parents=True, exist_ok=True)
        
    def organize_drafts(self):
        """Organize drafts by priority and date"""
        if not self.drafts_dir.exists():
            return
            
        draft_files = list(self.drafts_dir.glob("*.json"))
        
        # Group by priority
        high_priority = []
        medium_priority = []
        
        for draft_file in draft_files:
            try:
                with open(draft_file) as f:
                    draft = json.load(f)
                    
                if draft.get('priority') == 'high':
                    high_priority.append((draft_file, draft))
                else:
                    medium_priority.append((draft_file, draft))
                    
            except Exception as e:
                print(f"Error reading {draft_file}: {e}")
                
        return high_priority, medium_priority
        
    def clean_old_drafts(self, days_old=7):
        """Archive drafts older than specified days"""
        cutoff_date = datetime.now() - timedelta(days=days_old)
        archived_count = 0
        
        for draft_file in self.drafts_dir.glob("*.json"):
            try:
                # Check file modification time
                file_time = datetime.fromtimestamp(draft_file.stat().st_mtime)
                
                if file_time < cutoff_date:
                    # Move to archive
                    archive_path = self.archive_dir / draft_file.name
                    shutil.move(str(draft_file), str(archive_path))
                    archived_count += 1
                    
            except Exception as e:
                print(f"Error archiving {draft_file}: {e}")
                
        return archived_count
        
    def generate_summary_report(self):
        """Generate summary of current drafts"""
        high_priority, medium_priority = self.organize_drafts()
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "total_drafts": len(high_priority) + len(medium_priority),
            "high_priority": len(high_priority),
            "medium_priority": len(medium_priority),
            "high_priority_emails": [],
            "medium_priority_emails": []
        }
        
        # Add high priority details
        for draft_file, draft in high_priority:
            report["high_priority_emails"].append({
                "file": draft_file.name,
                "to": draft.get('to', ''),
                "subject": draft.get('subject', ''),
                "drafted_at": draft.get('drafted_at', '')
            })
            
        # Add medium priority details (limit to 10)
        for draft_file, draft in medium_priority[:10]:
            report["medium_priority_emails"].append({
                "file": draft_file.name,
                "to": draft.get('to', ''),
                "subject": draft.get('subject', ''),
                "drafted_at": draft.get('drafted_at', '')
            })
            
        return report
        
    def save_summary_report(self):
        """Save summary report to file"""
        report = self.generate_summary_report()
        
        report_file = Path("/Users/nguythe/AiCan_2.0/data/email_draft_summary.json")
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
            
        return report_file
        
    def run_maintenance(self):
        """Run all maintenance tasks"""
        print("🔧 Running email draft maintenance...")
        
        # Clean old drafts
        archived = self.clean_old_drafts()
        if archived > 0:
            print(f"📦 Archived {archived} old drafts")
            
        # Generate summary
        report_file = self.save_summary_report()
        print(f"📊 Summary report saved: {report_file}")
        
        # Show current status
        report = self.generate_summary_report()
        print(f"📧 Current drafts: {report['total_drafts']} total")
        print(f"🔴 High priority: {report['high_priority']}")
        print(f"🟡 Medium priority: {report['medium_priority']}")
        
        return report

if __name__ == "__main__":
    manager = EmailDraftManager()
    manager.run_maintenance()