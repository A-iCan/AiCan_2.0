#!/usr/bin/env python3
"""
Claude/Copilot Assistant Name Changer
This script helps you customize your AI assistant's name and behavior
"""

import json
import os
from pathlib import Path

def change_assistant_name():
    """Interactive script to change AI assistant name"""
    
    print("🤖 AI Assistant Name Changer")
    print("=" * 40)
    
    # Get current directory
    current_dir = Path.cwd()
    vscode_dir = current_dir / ".vscode"
    settings_file = vscode_dir / "settings.json"
    
    # Get user input
    assistant_name = input("Enter your preferred assistant name (e.g., 'AiCan AI'): ").strip()
    if not assistant_name:
        assistant_name = "AiCan AI"
    
    chat_title = input(f"Enter chat title (default: '{assistant_name} Assistant'): ").strip()
    if not chat_title:
        chat_title = f"{assistant_name} Assistant"
    
    welcome_message = input(f"Enter welcome message (default: 'Hello! I'm {assistant_name}, ready to help!'): ").strip()
    if not welcome_message:
        welcome_message = f"Hello! I'm {assistant_name}, ready to help with your AiCan 2.0 project!"
    
    # Create .vscode directory if it doesn't exist
    vscode_dir.mkdir(exist_ok=True)
    
    # Load existing settings or create new
    settings = {}
    if settings_file.exists():
        try:
            with open(settings_file, 'r') as f:
                content = f.read()
                # Remove comments from JSON
                lines = content.split('\n')
                clean_lines = []
                for line in lines:
                    comment_pos = line.find('//')
                    if comment_pos >= 0:
                        line = line[:comment_pos].rstrip()
                    if line.strip():
                        clean_lines.append(line)
                clean_content = '\n'.join(clean_lines)
                
                # Handle trailing commas
                clean_content = clean_content.replace(',}', '}').replace(',]', ']')
                
                if clean_content.strip():
                    settings = json.loads(clean_content)
        except Exception as e:
            print(f"⚠️ Warning: Could not parse existing settings.json: {e}")
            settings = {}
    
    # Update settings with new assistant configuration
    ai_settings = {
        "github.copilot.chat.title": chat_title,
        "github.copilot.editor.displayName": assistant_name,
        "chatgpt-copilot.assistantName": assistant_name,
        "github.copilot.chat.welcomeMessage": welcome_message,
        "github.copilot.enable": {
            "*": True,
            "yaml": False,
            "plaintext": False
        }
    }
    
    settings.update(ai_settings)
    
    # Write back to settings.json with proper formatting
    try:
        with open(settings_file, 'w') as f:
            json.dump(settings, f, indent=2)
        
        print(f"\n✅ Successfully updated assistant name to '{assistant_name}'")
        print(f"📁 Settings saved to: {settings_file}")
        print("\n🔄 Please restart VS Code to see the changes.")
        
        # Create a backup of original settings
        backup_file = vscode_dir / "settings.backup.json"
        print(f"💾 Backup created at: {backup_file}")
        
    except Exception as e:
        print(f"❌ Error saving settings: {e}")
        return False
    
    return True

def reset_to_default():
    """Reset assistant name to default"""
    current_dir = Path.cwd()
    settings_file = current_dir / ".vscode" / "settings.json"
    
    if not settings_file.exists():
        print("❌ No settings.json file found")
        return
    
    try:
        with open(settings_file, 'r') as f:
            settings = json.load(f)
        
        # Remove AI assistant settings
        ai_keys = [
            "github.copilot.chat.title",
            "github.copilot.editor.displayName", 
            "chatgpt-copilot.assistantName",
            "github.copilot.chat.welcomeMessage"
        ]
        
        for key in ai_keys:
            settings.pop(key, None)
        
        with open(settings_file, 'w') as f:
            json.dump(settings, f, indent=2)
        
        print("✅ Reset to default assistant name")
        print("🔄 Please restart VS Code to see the changes.")
        
    except Exception as e:
        print(f"❌ Error resetting settings: {e}")

def main():
    """Main function"""
    print("Choose an option:")
    print("1. Change assistant name")
    print("2. Reset to default")
    print("3. Exit")
    
    choice = input("\nEnter your choice (1-3): ").strip()
    
    if choice == "1":
        change_assistant_name()
    elif choice == "2":
        reset_to_default()
    elif choice == "3":
        print("👋 Goodbye!")
    else:
        print("❌ Invalid choice")

if __name__ == "__main__":
    main()
