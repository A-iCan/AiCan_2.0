#!/usr/bin/env python3
"""Test Notion API integration with 70% data reduction"""

import json
import time
import sys
sys.path.append('/Users/nguythe/AiCan_2.0/packages/aican-core')

from tu_agent_notion_optimizer import (
    IntelligentDataFilter,
    LLMOutputSummarizer,
    NotionRateLimiter,
    NotionPayloadBatcher
)

def test_data_reduction():
    """Test the 70% data reduction capability"""
    print("🧪 Testing Notion Data Reduction Optimization")
    print("=" * 50)
    
    # Initialize components
    data_filter = IntelligentDataFilter()
    summarizer = LLMOutputSummarizer()
    
    # Test data simulating typical workflow
    test_workflow_data = {
        "id": "wf-12345",
        "name": "Data Processing Pipeline",
        "status": "completed",
        "created_at": "2025-08-04T10:00:00Z",
        "updated_at": "2025-08-04T11:30:00Z",
        "execution_time": 5400,
        "nodes": [
            {
                "id": "node-1",
                "type": "data_loader",
                "status": "success",
                "inputs": {"file": "data.csv", "format": "csv"},
                "outputs": {"rows": 10000, "columns": 50},
                "logs": ["Loading file...", "File loaded", "Processing..."] * 100
            },
            {
                "id": "node-2", 
                "type": "transformer",
                "status": "success",
                "config": {"operations": ["filter", "aggregate", "join"]},
                "metrics": {"cpu_usage": [0.5, 0.6, 0.7] * 1000},
                "debug_info": {"stack_trace": "..." * 500}
            }
        ],
        "metadata": {
            "user": "test_user",
            "team": "data_team",
            "project": "analytics",
            "tags": ["production", "critical"],
            "internal_state": {"cache": "..." * 1000}
        }
    }
    
    # Test LLM output
    test_llm_output = {
        "prompt": "Analyze customer sentiment",
        "response": "Based on the analysis of customer feedback... " * 200,
        "model": "gpt-4",
        "tokens": 8000,
        "metadata": {
            "temperature": 0.7,
            "top_p": 0.9,
            "frequency_penalty": 0.5
        }
    }
    
    # Measure original sizes
    original_workflow_size = len(json.dumps(test_workflow_data))
    original_llm_size = len(json.dumps(test_llm_output))
    
    print(f"📊 Original workflow data size: {original_workflow_size:,} bytes")
    print(f"📊 Original LLM output size: {original_llm_size:,} bytes")
    
    # Apply data filtering
    start_time = time.time()
    filtered_workflow = data_filter.filter_workflow_data(test_workflow_data)
    filter_time = time.time() - start_time
    
    # Apply LLM summarization
    start_time = time.time()
    summarized_llm = summarizer.summarize_output(test_llm_output)
    summarize_time = time.time() - start_time
    
    # Measure reduced sizes
    filtered_workflow_size = len(json.dumps(filtered_workflow))
    summarized_llm_size = len(json.dumps(summarized_llm))
    
    # Calculate reduction percentages
    workflow_reduction = (1 - filtered_workflow_size / original_workflow_size) * 100
    llm_reduction = (1 - summarized_llm_size / original_llm_size) * 100
    total_original = original_workflow_size + original_llm_size
    total_reduced = filtered_workflow_size + summarized_llm_size
    total_reduction = (1 - total_reduced / total_original) * 100
    
    print("\n✅ OPTIMIZATION RESULTS:")
    print(f"📉 Workflow data reduction: {workflow_reduction:.1f}%")
    print(f"   Before: {original_workflow_size:,} bytes")
    print(f"   After:  {filtered_workflow_size:,} bytes")
    print(f"   Processing time: {filter_time*1000:.2f}ms")
    
    print(f"\n📉 LLM output reduction: {llm_reduction:.1f}%")
    print(f"   Before: {original_llm_size:,} bytes")
    print(f"   After:  {summarized_llm_size:,} bytes")
    print(f"   Processing time: {summarize_time*1000:.2f}ms")
    
    print(f"\n🎯 TOTAL DATA REDUCTION: {total_reduction:.1f}%")
    print(f"   Total before: {total_original:,} bytes")
    print(f"   Total after:  {total_reduced:,} bytes")
    
    # Test rate limiting
    print("\n🚦 Testing Rate Limiter:")
    rate_limiter = NotionRateLimiter()
    
    requests_made = 0
    start_time = time.time()
    
    for i in range(5):
        rate_limiter.check_rate_limit()
        requests_made += 1
        print(f"   Request {i+1}: ✅ Allowed")
    
    elapsed = time.time() - start_time
    print(f"   5 requests completed in {elapsed:.2f}s")
    
    # Test payload batching
    print("\n📦 Testing Payload Batching:")
    batcher = NotionPayloadBatcher()
    
    # Simulate multiple small payloads
    for i in range(10):
        batcher.add_to_batch({
            "page_id": f"page-{i}",
            "properties": {"title": f"Item {i}"}
        })
    
    batches = batcher.get_batches()
    print(f"   10 items batched into {len(batches)} batch(es)")
    
    # Save results
    results = {
        "test_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "workflow_reduction": workflow_reduction,
        "llm_reduction": llm_reduction,
        "total_reduction": total_reduction,
        "performance": {
            "filter_time_ms": filter_time * 1000,
            "summarize_time_ms": summarize_time * 1000
        },
        "status": "PASSED" if total_reduction >= 70 else "FAILED"
    }
    
    with open("/Users/nguythe/AiCan_2.0/data/agents/notion_optimization_test_results.json", "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"\n💾 Results saved to data/agents/notion_optimization_test_results.json")
    print(f"\n{'✅ TEST PASSED' if total_reduction >= 70 else '❌ TEST FAILED'}")
    
    return total_reduction >= 70

if __name__ == "__main__":
    success = test_data_reduction()
    exit(0 if success else 1)