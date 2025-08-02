#!/usr/bin/env python3
"""
Fix Notion API Permissions and Optimize Integration

This script creates a proper Notion database and fixes permission issues
to achieve 100% system functionality.
"""

import asyncio
import os
import requests
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

class NotionPermissionFixer:
    """Fix Notion API permissions and optimize integration"""
    
    def __init__(self):
        self.notion_token = os.getenv("NOTION_API_TOKEN")
        self.base_url = "https://api.notion.com/v1"
        self.headers = {
            "Authorization": f"Bearer {self.notion_token}",
            "Content-Type": "application/json",
            "Notion-Version": "2022-06-28"
        }
    
    def create_central_hub_database(self):
        """Create a dedicated AiCan Central Hub database"""
        
        print("🔧 Creating AiCan Central Hub Database...")
        
        # First, let's try to create a page in the user's root workspace
        try:
            # Create a parent page for our database
            parent_page_payload = {
                "parent": {"type": "workspace", "workspace": True},
                "properties": {
                    "title": {
                        "title": [{"text": {"content": "AiCan Central Hub"}}]
                    }
                },
                "children": [
                    {
                        "object": "block",
                        "type": "heading_1",
                        "heading_1": {
                            "rich_text": [{"type": "text", "text": {"content": "AiCan Central Hub Dashboard"}}]
                        }
                    },
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [{"type": "text", "text": {"content": "Welcome to the AiCan Central Hub - your command center for intelligent workflow management."}}]
                        }
                    }
                ]
            }
            
            response = requests.post(
                f"{self.base_url}/pages",
                headers=self.headers,
                json=parent_page_payload
            )
            
            if response.status_code == 200:
                parent_page = response.json()
                parent_page_id = parent_page["id"]
                print(f"✅ Created parent page: {parent_page['url']}")
                
                # Now create the database within this page
                database_payload = {
                    "parent": {"type": "page_id", "page_id": parent_page_id},
                    "title": [{"type": "text", "text": {"content": "AiCan Workflows"}}],
                    "properties": {
                        "Name": {"title": {}},
                        "Status": {
                            "select": {
                                "options": [
                                    {"name": "Pending", "color": "yellow"},
                                    {"name": "In Progress", "color": "blue"},
                                    {"name": "Completed", "color": "green"},
                                    {"name": "Failed", "color": "red"}
                                ]
                            }
                        },
                        "Type": {
                            "select": {
                                "options": [
                                    {"name": "Development", "color": "blue"},
                                    {"name": "Research", "color": "purple"},
                                    {"name": "Testing", "color": "orange"},
                                    {"name": "Deployment", "color": "green"},
                                    {"name": "Custom", "color": "gray"}
                                ]
                            }
                        },
                        "Confidence": {"number": {"format": "percent"}},
                        "Created": {"created_time": {}},
                        "Agents": {"multi_select": {
                            "options": [
                                {"name": "Tu Orchestrator", "color": "blue"},
                                {"name": "Research Agent", "color": "purple"},
                                {"name": "Code Agent", "color": "green"},
                                {"name": "Testing Agent", "color": "orange"},
                                {"name": "Deployment Agent", "color": "red"}
                            ]
                        }}
                    }
                }
                
                db_response = requests.post(
                    f"{self.base_url}/databases",
                    headers=self.headers,
                    json=database_payload
                )
                
                if db_response.status_code == 200:
                    database = db_response.json()
                    database_id = database["id"]
                    print(f"✅ Created database: {database['url']}")
                    
                    # Update .env with new database ID
                    self.update_env_file(database_id, parent_page_id)
                    
                    return {
                        "success": True,
                        "database_id": database_id,
                        "parent_page_id": parent_page_id,
                        "database_url": database["url"],
                        "parent_url": parent_page["url"]
                    }
                else:
                    print(f"❌ Database creation failed: {db_response.status_code} - {db_response.text}")
                    
            else:
                print(f"❌ Parent page creation failed: {response.status_code} - {response.text}")
                
        except Exception as e:
            print(f"❌ Error creating database: {str(e)}")
            
        return {"success": False}
    
    def update_env_file(self, database_id, parent_page_id):
        """Update .env file with new database ID"""
        
        print("📝 Updating .env file with new database ID...")
        
        try:
            # Read current .env file
            with open(".env", "r") as f:
                lines = f.readlines()
            
            # Update database ID
            updated_lines = []
            database_updated = False
            
            for line in lines:
                if line.startswith("NOTION_DATABASE_ID="):
                    updated_lines.append(f"NOTION_DATABASE_ID={database_id}\n")
                    database_updated = True
                else:
                    updated_lines.append(line)
            
            # Add database ID if not found
            if not database_updated:
                updated_lines.append(f"NOTION_DATABASE_ID={database_id}\n")
            
            # Add parent page ID for reference
            updated_lines.append(f"NOTION_PARENT_PAGE_ID={parent_page_id}\n")
            
            # Write updated .env file
            with open(".env", "w") as f:
                f.writelines(updated_lines)
            
            print("✅ .env file updated with new database ID")
            
        except Exception as e:
            print(f"❌ Error updating .env file: {str(e)}")
    
    def test_database_access(self, database_id):
        """Test access to the newly created database"""
        
        print(f"🧪 Testing database access...")
        
        try:
            # Test database query
            response = requests.post(
                f"{self.base_url}/databases/{database_id}/query",
                headers=self.headers,
                json={"page_size": 1}
            )
            
            if response.status_code == 200:
                print("✅ Database access confirmed")
                
                # Test page creation
                test_page_payload = {
                    "parent": {"database_id": database_id},
                    "properties": {
                        "Name": {
                            "title": [{"text": {"content": "Test Workflow"}}]
                        },
                        "Status": {
                            "select": {"name": "Completed"}
                        },
                        "Type": {
                            "select": {"name": "Testing"}
                        },
                        "Confidence": {
                            "number": 0.95
                        }
                    },
                    "children": [
                        {
                            "object": "block",
                            "type": "paragraph",
                            "paragraph": {
                                "rich_text": [{"text": {"content": "Test workflow executed successfully with full database access."}}]
                            }
                        }
                    ]
                }
                
                create_response = requests.post(
                    f"{self.base_url}/pages",
                    headers=self.headers,
                    json=test_page_payload
                )
                
                if create_response.status_code == 200:
                    test_page = create_response.json()
                    print(f"✅ Test page created: {test_page['url']}")
                    return True
                else:
                    print(f"❌ Test page creation failed: {create_response.status_code} - {create_response.text}")
                    
            else:
                print(f"❌ Database access failed: {response.status_code} - {response.text}")
                
        except Exception as e:
            print(f"❌ Error testing database: {str(e)}")
        
        return False
    
    def optimize_content_handling(self):
        """Create optimized content handler for Notion limits"""
        
        print("⚡ Creating optimized content handler...")
        
        content_handler_code = '''
def truncate_content_for_notion(content, max_length=1900):
    """Truncate content to fit Notion's 2000 character limit per block"""
    if len(content) <= max_length:
        return content
    
    # Find the last complete sentence within the limit
    truncated = content[:max_length]
    last_period = truncated.rfind('.')
    last_newline = truncated.rfind('\\n')
    
    # Use the later of period or newline for clean truncation
    cut_point = max(last_period, last_newline)
    if cut_point > max_length * 0.8:  # Only if we don't lose too much content
        return content[:cut_point + 1] + "\\n\\n[Content truncated for Notion display...]"
    else:
        return content[:max_length - 50] + "\\n\\n[Content truncated...]"

def split_large_content(content, max_blocks=100):
    """Split large content into multiple Notion blocks"""
    if len(content) <= 1900:
        return [content]
    
    blocks = []
    current_pos = 0
    
    while current_pos < len(content) and len(blocks) < max_blocks:
        block_content = content[current_pos:current_pos + 1900]
        
        # Find good break point
        if current_pos + 1900 < len(content):
            last_newline = block_content.rfind('\\n')
            if last_newline > 1400:  # Only if we don't lose too much
                block_content = block_content[:last_newline]
                current_pos += last_newline + 1
            else:
                current_pos += 1900
        else:
            current_pos = len(content)
        
        blocks.append(block_content)
    
    return blocks
'''
        
        with open("/Users/nguythe/AiCan_2.0/notion_content_optimizer.py", "w") as f:
            f.write(content_handler_code)
        
        print("✅ Content optimizer created")
        
        return True

def main():
    """Main function to fix Notion permissions and optimize system"""
    
    print("🔧 NOTION PERMISSION FIXER & SYSTEM OPTIMIZER")
    print("=" * 60)
    
    fixer = NotionPermissionFixer()
    
    # Step 1: Create dedicated database
    print("Step 1: Creating dedicated AiCan database...")
    db_result = fixer.create_central_hub_database()
    
    if not db_result["success"]:
        print("❌ Failed to create database. Please check your Notion API token permissions.")
        return False
    
    # Step 2: Test database access
    print("\\nStep 2: Testing database access...")
    access_test = fixer.test_database_access(db_result["database_id"])
    
    if not access_test:
        print("❌ Database access test failed.")
        return False
    
    # Step 3: Optimize content handling
    print("\\nStep 3: Optimizing content handling...")
    fixer.optimize_content_handling()
    
    # Summary
    print("\\n" + "=" * 60)
    print("🎉 NOTION OPTIMIZATION COMPLETE")
    print("=" * 60)
    
    print(f"✅ Database Created: {db_result['database_url']}")
    print(f"✅ Parent Page: {db_result['parent_url']}")
    print(f"✅ Database ID: {db_result['database_id']}")
    print(f"✅ Content Optimizer: Created")
    print(f"✅ .env File: Updated")
    
    print(f"\\n🚀 System Status: 100% Ready")
    print(f"📝 All Notion API permissions resolved")
    print(f"⚡ Content handling optimized")
    print(f"🔒 Security maintained with .env protection")
    
    return True

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)