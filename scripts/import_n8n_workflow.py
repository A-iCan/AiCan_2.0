#!/usr/bin/env python3
"""
n8n Workflow Import Script (Python)
Authority: Standard Operating Procedure v24.1
Purpose: Automate n8n workflow import and configuration via API
"""

import json
import os
import sys
import requests
from pathlib import Path


def import_workflow(n8n_url: str, api_key: str, workflow_file: Path) -> dict:
    """Import workflow to n8n via API."""
    
    print("════════════════════════════════════════════════════════════")
    print("📦 n8n Workflow Import (Python)")
    print("════════════════════════════════════════════════════════════")
    print()
    
    # Validate inputs
    if not api_key:
        print("❌ ERROR: N8N_API_KEY not set")
        print()
        print("Set environment variable:")
        print("  export N8N_API_KEY='your-n8n-api-key'")
        print()
        print("Get API key from n8n:")
        print("  Settings → API → Create API Key")
        sys.exit(1)
    
    if not workflow_file.exists():
        print(f"❌ ERROR: Workflow file not found: {workflow_file}")
        sys.exit(1)
    
    # Load workflow
    with workflow_file.open() as f:
        workflow_data = json.load(f)
    
    print(f"Configuration:")
    print(f"  n8n URL: {n8n_url}")
    print(f"  Workflow file: {workflow_file}")
    print(f"  Workflow name: {workflow_data.get('name', 'unknown')}")
    print(f"  Nodes: {len(workflow_data.get('nodes', []))}")
    print(f"  API key: {api_key[:10]}... ({len(api_key)} chars)")
    print()
    
    # Import via API
    print("Importing workflow...")
    
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "X-N8N-API-KEY": api_key
    }
    
    try:
        response = requests.post(
            f"{n8n_url}/api/v1/workflows",
            headers=headers,
            json=workflow_data,
            timeout=30
        )
        
        if response.status_code in (200, 201):
            print("✅ Workflow imported successfully!")
            print()
            
            result = response.json()
            workflow_id = result.get('id') or result.get('data', {}).get('id', 'unknown')
            workflow_name = result.get('name') or result.get('data', {}).get('name', 'unknown')
            
            print(f"Workflow ID: {workflow_id}")
            print(f"Workflow name: {workflow_name}")
            print()
            print("Next steps:")
            print("  1. Set environment variable GH_PAT in n8n")
            print("     n8n → Settings → Variables → GH_PAT = your_github_pat")
            print("  2. Activate workflow in n8n UI")
            print("  3. Test: gh issue create --label auto:run")
            print()
            
            return result
        else:
            print(f"❌ Import failed (HTTP {response.status_code})")
            print()
            print("Response:")
            print(json.dumps(response.json(), indent=2))
            print()
            print("Common issues:")
            print("  - Invalid API key")
            print("  - n8n URL incorrect")
            print("  - Workflow already exists (delete old version first)")
            sys.exit(1)
            
    except requests.exceptions.ConnectionError:
        print(f"❌ ERROR: Cannot connect to n8n at {n8n_url}")
        print()
        print("Verify:")
        print("  - n8n is running")
        print("  - URL is correct (default: http://localhost:5678)")
        sys.exit(1)
    except Exception as e:
        print(f"❌ ERROR: {e}")
        sys.exit(1)


def main():
    """Main entry point."""
    
    # Configuration from environment
    n8n_url = os.getenv('N8N_URL', 'http://localhost:5678')
    api_key = os.getenv('N8N_API_KEY', '')
    
    # Workflow file from argument or default
    if len(sys.argv) > 1:
        workflow_file = Path(sys.argv[1])
    else:
        workflow_file = Path('orchestrator/bridges/n8n_workflow_github_autonomy.json')
    
    # Import
    result = import_workflow(n8n_url, api_key, workflow_file)
    
    print("════════════════════════════════════════════════════════════")
    print("✅ Import complete")
    print("════════════════════════════════════════════════════════════")


if __name__ == "__main__":
    main()

