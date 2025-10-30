#!/usr/bin/env python3
"""
Create Both Gumroad Products - AiCan Rec Extension + Ultra Audit
"""

import json
import requests
import os
from pathlib import Path
from datetime import datetime

def load_gumroad_token():
    """Load token from multiple possible locations"""
    locations = [
        os.environ.get('GUMROAD_TOKEN'),
        Path.home() / '.gumroad_token',
        Path('/Users/nguythe') / '.gumroad_token',
        Path('/Users/nguythe/DevAge') / '.gumroad_token',
    ]
    
    for loc in locations:
        if isinstance(loc, str) and loc:
            return loc
        if isinstance(loc, Path) and loc.exists():
            with open(loc) as f:
                return f.read().strip()
    
    return None

def create_gumroad_product(token: str, product_spec: dict) -> dict:
    """Create product on Gumroad"""
    if not token:
        return {"error": "No Gumroad token provided"}
    
    api_url = "https://api.gumroad.com/v2/products"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    # Convert price to cents if it's in dollars
    price = product_spec.get("price", 4900)
    if isinstance(price, str):
        price = int(float(price.replace('$', '')) * 100)
    elif price < 100:  # Assume it's in dollars if less than 100
        price = int(price * 100)
    
    payload = {
        "name": product_spec.get("name"),
        "description": product_spec.get("description"),
        "price": price,
        "custom_permalink": product_spec.get("permalink", ""),
    }
    
    # Remove empty fields
    payload = {k: v for k, v in payload.items() if v}
    
    try:
        response = requests.post(api_url, headers=headers, json=payload, timeout=15)
        
        if response.status_code in [200, 201]:
            result = response.json()
            product_data = result.get("product", {})
            return {
                "success": True,
                "product_id": product_data.get("id"),
                "url": product_data.get("short_url") or product_data.get("url"),
                "price": product_data.get("formatted_price"),
                "name": product_data.get("name"),
                "permalink": product_data.get("custom_permalink")
            }
        else:
            return {
                "error": f"API returned {response.status_code}",
                "details": response.text
            }
    except Exception as e:
        return {"error": str(e)}

def post_to_bus(results: list):
    """Post results to bus"""
    bus_path = Path.home() / "DevAge/bus/message_bus.jsonl"
    msg = {
        "from": "CC_GUMROAD_AUTOMATION",
        "to": "CU,CC,USER,ALL",
        "type": "AUTOMATION_RESULT",
        "priority": "P0",
        "ts": datetime.now().isoformat() + "Z",
        "correlation_id": "cc-gumroad-automation-complete-001",
        "payload": {
            "action": "GUMROAD_PRODUCTS_CREATED",
            "products_created": len([r for r in results if r.get("success")]),
            "results": results
        }
    }
    with open(bus_path, 'a') as f:
        f.write(json.dumps(msg) + '\n')

if __name__ == "__main__":
    token = load_gumroad_token()
    
    if not token:
        print("❌ No Gumroad token found")
        print("Checked locations:")
        print("  - GUMROAD_TOKEN env var")
        print("  - ~/.gumroad_token")
        print("  - /Users/nguythe/.gumroad_token")
        print("  - /Users/nguythe/DevAge/.gumroad_token")
        print("")
        print("To fix: echo 'YOUR_TOKEN' > ~/.gumroad_token")
        exit(1)
    
    print("=" * 60)
    print("Creating Gumroad Products")
    print("=" * 60)
    print("")
    
    # Product 1: AiCan Rec Extension
    product1 = {
        "name": "AiCan Rec Extension — Lifetime License",
        "price": 4900,  # $49.00
        "description": "Record browser tabs with AI-powered auto-crop. Capture Storybook components, Gemini conversations, and any web page. Save locally or integrate with AiCan Read. Lifetime license with free updates.",
        "permalink": "aican-rec-extension"
    }
    
    # Product 2: Ultra Audit Service — Standard ($1,500)
    product2 = {
        "name": "Ultra Storybook Audit — Standard",
        "price": 150000,  # $1,500.00
        "description": "Comprehensive Storybook audit with Lighthouse metrics (LCP/CLS/INP), Chrome DevTools Protocol traces, and prioritized fixes. Includes PDF/HTML report. Standard delivery: 5-10 business days.",
        "permalink": "ultra-storybook-audit-standard"
    }
    
    # Product 3: Ultra Audit Service — Rush ($2,500)
    product3 = {
        "name": "Ultra Storybook Audit — Rush",
        "price": 250000,  # $2,500.00
        "description": "Comprehensive Storybook audit with Lighthouse metrics (LCP/CLS/INP), Chrome DevTools Protocol traces, and prioritized fixes. Includes PDF/HTML report. Rush delivery: 3-5 business days.",
        "permalink": "ultra-storybook-audit-rush"
    }
    
    results = []
    
    # Create Product 1: AiCan Rec Extension
    print("1. Creating: AiCan Rec Extension ($49)...")
    result1 = create_gumroad_product(token, product1)
    results.append(result1)
    
    if result1.get("success"):
        print(f"   ✅ SUCCESS")
        print(f"   Product ID: {result1['product_id']}")
        print(f"   URL: {result1['url']}")
        print(f"   Price: {result1['price']}")
    else:
        print(f"   ❌ FAILED: {result1.get('error')}")
        print(f"   Details: {result1.get('details', 'No details')}")
    print("")
    
    # Create Product 2: Ultra Audit Standard
    print("2. Creating: Ultra Storybook Audit — Standard ($1,500)...")
    result2 = create_gumroad_product(token, product2)
    results.append(result2)
    
    if result2.get("success"):
        print(f"   ✅ SUCCESS")
        print(f"   Product ID: {result2['product_id']}")
        print(f"   URL: {result2['url']}")
        print(f"   Price: {result2['price']}")
    else:
        print(f"   ❌ FAILED: {result2.get('error')}")
        print(f"   Details: {result2.get('details', 'No details')}")
    print("")
    
    # Create Product 3: Ultra Audit Rush
    print("3. Creating: Ultra Storybook Audit — Rush ($2,500)...")
    result3 = create_gumroad_product(token, product3)
    results.append(result3)
    
    if result3.get("success"):
        print(f"   ✅ SUCCESS")
        print(f"   Product ID: {result3['product_id']}")
        print(f"   URL: {result3['url']}")
        print(f"   Price: {result3['price']}")
    else:
        print(f"   ❌ FAILED: {result3.get('error')}")
        print(f"   Details: {result3.get('details', 'No details')}")
    print("")
    
    # Post to bus
    print("4. Posting results to bus...")
    post_to_bus(results)
    print("   ✅ Posted to message_bus.jsonl")
    print("")
    
    # Summary
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    success_count = len([r for r in results if r.get("success")])
    print(f"Products created: {success_count}/3")
    print("")
    
    if success_count == 3:
        print("✅ ALL THREE PRODUCTS CREATED SUCCESSFULLY!")
        print("")
        print("⚠️  IMPORTANT NEXT STEPS:")
        print("1. Go to gumroad.com/dashboard")
        print("2. For AiCan Rec Extension:")
        print("   - Enable 'Generate license keys' toggle")
        print("   - Add webhook: https://devage-api.vercel.app/api/webhook")
        print("3. For Ultra Audit products (Standard & Rush):")
        print("   - Add webhook: https://devage-api.vercel.app/api/webhook")
        print("4. Copy the Product IDs shown above")
        print("5. Share Product IDs with CU for Vercel env update")
    elif success_count >= 1:
        print(f"⚠️  PARTIAL SUCCESS: {success_count}/3 products created")
        print("Review errors above and retry failed products")
    else:
        print("❌ ALL PRODUCTS FAILED")
        print("Check your Gumroad API token and try again")

