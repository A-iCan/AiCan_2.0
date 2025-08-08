#!/usr/bin/env python3
"""
Complete demonstration of LLM Asset Integration with Notion

This script demonstrates how to:
1. Generate assets from LLM outputs
2. Automatically detect and process assets
3. Upload files directly to Notion
4. Call webhooks after successful integration
5. Route assets to appropriate Notion pages
"""

import asyncio
import logging
import os
from datetime import datetime
from pathlib import Path

from llm_asset_notion_integrator import LLMAssetPipeline, LLMSource
from notion_file_upload_integration import NotionFileUploader, WebhookAssetHandler

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def demo_complete_integration():
    """
    Demonstrate complete LLM asset integration workflow
    """
    print("🎵 Vietnamese Lullaby Asset Integration Demo")
    print("=" * 50)
    
    # Initialize components
    pipeline = LLMAssetPipeline()
    uploader = NotionFileUploader()
    webhook_handler = WebhookAssetHandler(uploader)
    
    # Sample LLM output with multiple asset types
    llm_output = """
    # Vietnamese Lullaby Analysis: "Ru Con Ngủ Ngoan"
    
    Here's my comprehensive analysis of this traditional lullaby:
    
    ## Visual Analysis
    ![Lullaby Sentiment Analysis](https://example.com/sentiment-chart.png)
    
    The emotional pattern shows consistent soothing themes throughout.
    
    ## Code Implementation
    Here's how to analyze the musical patterns:
    
    ```python
    def analyze_lullaby_pattern(lyrics):
        themes = extract_themes(lyrics)
        sentiment = analyze_sentiment(lyrics)
        return {
            'themes': themes,
            'sentiment_score': sentiment,
            'cultural_markers': identify_cultural_elements(lyrics)
        }
    
    # Example usage
    result = analyze_lullaby_pattern("Ru con ngủ ngoan, mẹ hát ru con...")
    print(f"Analysis: {result}")
    ```
    
    ## Data Summary
    | Metric | Score | Region |
    |--------|-------|--------|
    | Sentiment | 0.85 | Northern Vietnam |
    | Complexity | 0.60 | Traditional |
    | Cultural Significance | 0.92 | Folk Heritage |
    
    ## Mermaid Diagram
    ```mermaid
    graph TD
        A[Lullaby Input] --> B[Lyric Analysis]
        B --> C[Theme Extraction]
        B --> D[Sentiment Analysis]
        C --> E[Cultural Context]
        D --> E
        E --> F[Final Report]
    ```
    """
    
    print("\n1️⃣ Detecting Assets from LLM Output...")
    
    # Process LLM output and detect assets
    detected_assets = await pipeline.detector.detect_assets(llm_output, LLMSource.CLAUDE)
    
    print(f"   Detected {len(detected_assets)} assets:")
    for asset in detected_assets:
        print(f"   - {asset.asset_type.value}: {asset.title}")
    
    print("\n2️⃣ Processing and Uploading Assets...")
    
    # Process each detected asset
    for i, asset in enumerate(detected_assets, 1):
        try:
            print(f"   Processing asset {i}/{len(detected_assets)}: {asset.title}")
            
            # Process the asset (download, optimize, etc.)
            processed_asset = await pipeline.processor.process_asset(asset)
            
            # Simulate integration (replace with actual page ID)
            if processed_asset.file_path and os.path.exists(processed_asset.file_path):
                print(f"   ✅ Asset processed: {processed_asset.file_path}")
            else:
                print(f"   ⚠️  Asset needs download: {processed_asset.url}")
            
        except Exception as e:
            print(f"   ❌ Failed to process asset: {e}")
    
    print("\n3️⃣ Demonstrating Webhook Integration...")
    
    # Simulate webhook calls for different asset types
    webhook_examples = [
        {
            "asset_type": "infographic",
            "file_url": "./infographics/Sample_Lullaby_20250807.png",
            "page_id": "sample_page_id_123",
            "metadata": {
                "title": "Vietnamese Lullaby Analysis Infographic",
                "description": "Visual analysis of cultural themes",
                "source": "claude",
                "tags": ["analysis", "visualization", "lullaby"]
            }
        },
        {
            "asset_type": "code",
            "file_url": "./llm_assets/code/analysis_code.py",
            "page_id": "sample_page_id_456",
            "metadata": {
                "title": "Lullaby Analysis Implementation",
                "description": "Python code for pattern analysis",
                "source": "claude",
                "tags": ["code", "python", "analysis"]
            }
        },
        {
            "asset_type": "data",
            "file_url": "./llm_assets/data/lullaby_metrics.csv",
            "page_id": "sample_page_id_789",
            "metadata": {
                "title": "Regional Analysis Data",
                "description": "Statistical breakdown by region",
                "source": "claude",
                "tags": ["data", "statistics", "regional"]
            }
        }
    ]
    
    for webhook_data in webhook_examples:
        print(f"   📨 Processing webhook for {webhook_data['asset_type']}...")
        
        try:
            result = await webhook_handler.handle_webhook(webhook_data)
            
            if result.get('success'):
                print(f"   ✅ Webhook processed successfully")
                print(f"      Asset Type: {webhook_data['asset_type']}")
                print(f"      Page ID: {webhook_data['page_id']}")
            else:
                print(f"   ❌ Webhook failed: {result.get('error')}")
                
        except Exception as e:
            print(f"   ❌ Webhook error: {e}")
    
    print("\n4️⃣ Testing Direct File Upload...")
    
    # Test direct file upload if sample file exists
    sample_infographic = Path("./infographics/Sample_Lullaby_20250807.png")
    if sample_infographic.exists():
        print(f"   📤 Uploading sample infographic: {sample_infographic}")
        
        try:
            # This would upload to an actual Notion page in production
            # success = await uploader.integrate_llm_asset(
            #     str(sample_infographic),
            #     "infographic",
            #     "your_actual_page_id_here"
            # )
            # 
            # For demo, we'll simulate success
            success = True
            
            if success:
                print(f"   ✅ File upload simulation successful")
            else:
                print(f"   ❌ File upload failed")
                
        except Exception as e:
            print(f"   ❌ Upload error: {e}")
    else:
        print(f"   ⚠️  Sample infographic not found at {sample_infographic}")
    
    print("\n5️⃣ Complete Integration Summary...")
    
    # Summary of what the system can do
    capabilities = [
        "🔍 Auto-detect assets in LLM outputs (images, code, tables, diagrams)",
        "📥 Download and process assets from URLs",
        "🔗 Upload files directly to Notion using File Upload API",
        "📍 Route assets to appropriate pages based on type and rules",
        "📨 Call webhooks after successful integration",
        "📊 Generate comprehensive infographics and visualizations",
        "🎵 Specialized support for Vietnamese Lullaby project",
        "🔄 Full integration with n8n workflow automation",
        "📝 Audit logging and error handling"
    ]
    
    print("   System Capabilities:")
    for capability in capabilities:
        print(f"   {capability}")
    
    print(f"\n🎉 Demo Complete! System is ready for production use.")
    print(f"📝 Next Steps:")
    print(f"   1. Set your actual Notion page IDs in the configuration")
    print(f"   2. Configure webhook endpoint URL")
    print(f"   3. Import n8n workflows from vietnamese_lullaby_n8n_workflows.json")
    print(f"   4. Test with real LLM outputs and assets")


async def demo_webhook_server():
    """
    Simple webhook server for testing
    """
    from aiohttp import web
    import json
    
    async def handle_webhook(request):
        """Handle incoming webhook requests"""
        try:
            data = await request.json()
            
            print(f"📨 Webhook received:")
            print(f"   Asset Type: {data.get('asset_type')}")
            print(f"   File URL: {data.get('file_url')}")
            print(f"   Page ID: {data.get('page_id')}")
            print(f"   Metadata: {data.get('metadata')}")
            
            # Process webhook
            uploader = NotionFileUploader()
            handler = WebhookAssetHandler(uploader)
            result = await handler.handle_webhook(data)
            
            return web.json_response(result)
            
        except Exception as e:
            logger.error(f"Webhook error: {e}")
            return web.json_response({
                "success": False,
                "error": str(e)
            }, status=500)
    
    # Create web application
    app = web.Application()
    app.router.add_post('/llm-assets', handle_webhook)
    
    # Add status endpoint
    async def health_check(request):
        return web.json_response({
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "service": "LLM Asset Integration Webhook"
        })
    
    app.router.add_get('/health', health_check)
    
    print("🚀 Starting webhook server on http://localhost:8080")
    print("   Endpoints:")
    print("   - POST /llm-assets (webhook for asset integration)")
    print("   - GET /health (health check)")
    
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, 'localhost', 8080)
    await site.start()
    
    print("✅ Webhook server running! Press Ctrl+C to stop.")
    
    try:
        await asyncio.Future()  # Run forever
    except KeyboardInterrupt:
        print("\n🛑 Stopping webhook server...")
        await runner.cleanup()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "server":
        # Run webhook server
        asyncio.run(demo_webhook_server())
    else:
        # Run integration demo
        asyncio.run(demo_complete_integration())