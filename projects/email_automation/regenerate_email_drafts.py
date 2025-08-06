#!/usr/bin/env python3
"""
Regenerate existing email drafts with enhanced natural responses
"""

import json
import os
from pathlib import Path
from enhanced_email_responder import EnhancedEmailResponder

def regenerate_drafts():
    """Regenerate all existing drafts with better responses"""
    drafts_dir = Path("/Users/nguythe/AiCan_2.0/data/email_drafts")
    responder = EnhancedEmailResponder()
    
    if not drafts_dir.exists():
        print("No drafts directory found.")
        return
        
    draft_files = list(drafts_dir.glob("*.json"))
    updated_count = 0
    
    print(f"Regenerating {len(draft_files)} drafts with natural responses...")
    print("=" * 60)
    
    for draft_file in draft_files:
        try:
            # Read existing draft
            with open(draft_file) as f:
                draft = json.load(f)
                
            # Get original email info
            original_email = draft.get('original_email', {})
            if not original_email:
                continue
                
            # Generate new response
            response_data = responder.generate_natural_response(
                original_email.get('subject', ''),
                original_email.get('sender', ''),
                original_email.get('body', '')
            )
            
            # Update draft with new response
            old_response = draft.get('body', '')
            draft['body'] = response_data['response']
            draft['enhanced'] = True
            draft['context'] = response_data['context']
            
            # Save updated draft
            with open(draft_file, 'w') as f:
                json.dump(draft, f, indent=2)
                
            updated_count += 1
            
            # Show before/after
            print(f"\n📧 Updated: {draft_file.name}")
            print(f"To: {draft.get('to', '')}")
            print(f"Subject: {draft.get('subject', '')}")
            print(f"Context Type: {response_data['context']['type']}")
            print(f"Old Response Preview: {old_response[:100]}...")
            print(f"New Response: {response_data['response']}")
            print("-" * 40)
            
        except Exception as e:
            print(f"Error updating {draft_file}: {e}")
            
    print(f"\n✅ Updated {updated_count} drafts with natural responses")
    
def show_comparison():
    """Show comparison of old vs new responses"""
    examples = [
        {
            "file": "gmail_20250804_034413_medium.json",
            "description": "Citi AutoPay Reminder"
        },
        {
            "file": "gmail_20250804_033954_high.json", 
            "description": "OHSU Academic Email"
        },
        {
            "file": "gmail_20250804_034006_medium.json",
            "description": "Perplexity Invitation"
        }
    ]
    
    drafts_dir = Path("/Users/nguythe/AiCan_2.0/data/email_drafts")
    
    print("\n📊 RESPONSE COMPARISON")
    print("=" * 60)
    
    for example in examples:
        draft_file = drafts_dir / example["file"]
        if draft_file.exists():
            try:
                with open(draft_file) as f:
                    draft = json.load(f)
                    
                print(f"\n{example['description']}:")
                print(f"To: {draft.get('to', '')}")
                print(f"Enhanced Response:\n{draft.get('body', '')}")
                print("-" * 40)
            except:
                pass

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--show":
        show_comparison()
    else:
        regenerate_drafts()
        print("\nRun with --show to see example comparisons")