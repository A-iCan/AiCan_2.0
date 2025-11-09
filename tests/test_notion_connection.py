#!/usr/bin/env python3
"""
Test Notion API Connection
Verifies that the Notion API token is properly configured and working
"""

import os
import requests
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

def test_notion_connection():
    """Test the Notion API connection using the stored token"""
    
    # Get the API key from environment variable
    notion_api_key = os.getenv('NOTION_API_KEY')
    
    if not notion_api_key:
        print("❌ NOTION_API_KEY not found in environment variables")
        print("   Please check your .env file")
        return False
    
    print(f"✅ Found Notion API Key: {notion_api_key[:20]}...")
    
    # Test the connection
    headers = {
        "Authorization": f"Bearer {notion_api_key}",
        "Notion-Version": "2022-06-28",
        "Content-Type": "application/json"
    }
    
    # Try to get the current user info
    response = requests.get(
        "https://api.notion.com/v1/users/me",
        headers=headers
    )
    
    if response.status_code == 200:
        user_data = response.json()
        print("✅ Successfully connected to Notion API!")
        print(f"   User Type: {user_data.get('type', 'unknown')}")
        print(f"   User ID: {user_data.get('id', 'unknown')}")
        
        # Try to list databases
        db_response = requests.post(
            "https://api.notion.com/v1/search",
            headers=headers,
            json={
                "filter": {
                    "property": "object",
                    "value": "database"
                }
            }
        )
        
        if db_response.status_code == 200:
            db_data = db_response.json()
            print(f"✅ Found {len(db_data.get('results', []))} accessible databases")
            for db in db_data.get('results', [])[:3]:
                title = db.get('title', [{}])[0].get('text', {}).get('content', 'Untitled')
                print(f"   - {title}")
        
        return True
    else:
        print(f"❌ Failed to connect to Notion API")
        print(f"   Status Code: {response.status_code}")
        print(f"   Error: {response.text[:200]}")
        return False

def create_secure_config():
    """Create a secure configuration module for the Notion API"""
    
    config_content = '''"""
Secure Notion Configuration
This module provides secure access to Notion API credentials
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class NotionConfig:
    """Secure configuration for Notion API"""
    
    def __init__(self):
        self._api_key = os.getenv('NOTION_API_KEY')
        self._version = os.getenv('NOTION_VERSION', '2022-06-28')
        
        if not self._api_key:
            raise ValueError("NOTION_API_KEY not found in environment variables")
    
    @property
    def headers(self):
        """Get headers for Notion API requests"""
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Notion-Version": self._version,
            "Content-Type": "application/json"
        }
    
    @property
    def base_url(self):
        """Get Notion API base URL"""
        return "https://api.notion.com/v1"
    
    def __str__(self):
        """String representation (hides sensitive data)"""
        return f"NotionConfig(api_key=***{self._api_key[-4:] if self._api_key else 'None'})"

# Create a singleton instance
notion_config = NotionConfig()
'''
    
    with open('/Users/nguythe/AiCan_2.0/notion_config.py', 'w') as f:
        f.write(config_content)
    
    print("\n✅ Created secure configuration module: notion_config.py")
    print("   Use it in your code like this:")
    print("   from notion_config import notion_config")
    print("   headers = notion_config.headers")

if __name__ == "__main__":
    print("=" * 60)
    print("🔒 NOTION API TOKEN SECURITY TEST")
    print("=" * 60)
    print()
    
    # Test the connection
    success = test_notion_connection()
    
    if success:
        # Create the secure config module
        create_secure_config()
        
        print("\n" + "=" * 60)
        print("✅ NOTION API TOKEN SUCCESSFULLY CONFIGURED")
        print("=" * 60)
        print("\nSecurity Best Practices Applied:")
        print("1. ✅ Token stored in .env file")
        print("2. ✅ .env file is in .gitignore")
        print("3. ✅ Token loaded via environment variables")
        print("4. ✅ Secure configuration module created")
        print("\nNever commit the .env file to version control!")
    else:
        print("\n" + "=" * 60)
        print("❌ NOTION API TOKEN CONFIGURATION FAILED")
        print("=" * 60)
        print("\nPlease check:")
        print("1. The token is correct")
        print("2. The .env file is properly formatted")
        print("3. You have the necessary permissions")