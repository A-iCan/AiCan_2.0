#!/usr/bin/env python3
"""
Email Draft Viewer - Review all drafted responses before sending
"""

import json
import os
from pathlib import Path
from datetime import datetime

def view_drafts():
    """Display all email drafts in a readable format"""
    drafts_dir = Path("/Users/nguythe/AiCan_2.0/data/email_drafts")
    
    if not drafts_dir.exists():
        print("No drafts directory found.")
        return
        
    draft_files = sorted(drafts_dir.glob("*.json"))
    
    if not draft_files:
        print("No draft emails found.")
        return
        
    print(f"📧 Found {len(draft_files)} draft responses")
    print("=" * 60)
    
    for i, draft_file in enumerate(draft_files, 1):
        try:
            with open(draft_file) as f:
                draft = json.load(f)
                
            print(f"\n📨 DRAFT #{i} - {draft['priority'].upper()} PRIORITY")
            print(f"File: {draft_file.name}")
            print(f"To: {draft['to']}")
            print(f"Subject: {draft['subject']}")
            print(f"Drafted: {draft['drafted_at']}")
            print("-" * 40)
            print("DRAFT RESPONSE:")
            print(draft['body'])
            print("-" * 40)
            print("ORIGINAL EMAIL PREVIEW:")
            original = draft['original_email']
            print(f"From: {original['sender']}")
            print(f"Subject: {original['subject']}")
            print(f"Body: {original['body'][:200]}...")
            print("=" * 60)
            
        except Exception as e:
            print(f"Error reading {draft_file}: {e}")
            
    print(f"\n✅ All {len(draft_files)} drafts reviewed.")
    print("\n🔒 IMPORTANT: These are DRAFTS ONLY - nothing has been sent!")
    print("💡 Review each draft and manually send from your email client if approved.")

def show_recent_drafts(limit=5):
    """Show only the most recent drafts"""
    drafts_dir = Path("/Users/nguythe/AiCan_2.0/data/email_drafts")
    draft_files = sorted(drafts_dir.glob("*.json"), reverse=True)[:limit]
    
    print(f"📧 Showing {len(draft_files)} most recent drafts")
    print("=" * 60)
    
    for i, draft_file in enumerate(draft_files, 1):
        try:
            with open(draft_file) as f:
                draft = json.load(f)
                
            print(f"\n📨 RECENT DRAFT #{i} - {draft['priority'].upper()}")
            print(f"To: {draft['to']}")
            print(f"Subject: {draft['subject']}")
            print(f"Preview: {draft['body'][:100]}...")
            print("-" * 30)
            
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--recent":
        show_recent_drafts()
    else:
        view_drafts()