#!/usr/bin/env python3
"""
Test actual payload reduction achieved by the optimizer
"""

import json
import asyncio
import sys
sys.path.append('/Users/nguythe/AiCan_2.0')

# Import just the necessary classes
import hashlib
from dataclasses import dataclass
from collections import defaultdict

@dataclass
class DataFilterConfig:
    """Configuration for intelligent data filtering"""
    priority_threshold: float = 0.7
    max_content_length: int = 2000
    aggregate_similar: bool = True
    filter_noise: bool = True
    summarize_verbose: bool = True
    retention_days: int = 7

class IntelligentDataFilter:
    """Filter and prioritize data before Notion sync"""
    
    def __init__(self, config: DataFilterConfig):
        self.config = config
        self.seen_hashes = set()
    
    def filter_workflow_data(self, workflow_data):
        """Apply intelligent filtering to workflow data"""
        filtered = workflow_data.copy()
        
        # Filter phases - keep only significant ones
        if "phases" in filtered:
            filtered["phases"] = self._filter_phases(filtered["phases"])
        
        # Filter agents - aggregate similar roles
        if "agents" in filtered:
            filtered["agents"] = self._aggregate_agents(filtered["agents"])
        
        # Filter results - summarize verbose outputs
        if "results" in filtered:
            filtered["results"] = self._summarize_results(filtered["results"])
        
        # Add priority scoring
        filtered["priority_score"] = self._calculate_priority(filtered)
        
        return filtered
    
    def _filter_phases(self, phases):
        """Filter phases to keep only significant ones"""
        significant_phases = []
        
        for phase in phases:
            # Skip phases with low confidence or trivial operations
            if phase.get("confidence", 0) < 0.5:
                continue
            
            # Skip duplicate phases
            phase_hash = self._hash_content(str(phase))
            if phase_hash in self.seen_hashes:
                continue
            
            self.seen_hashes.add(phase_hash)
            significant_phases.append(phase)
        
        return significant_phases[:10]  # Limit to top 10 phases
    
    def _aggregate_agents(self, agents):
        """Aggregate similar agents by role"""
        agent_groups = defaultdict(list)
        
        for agent in agents:
            if isinstance(agent, dict):
                role = agent.get("role", "general")
            else:
                role = str(agent)
            
            agent_groups[role].append(agent)
        
        aggregated = []
        for role, group in agent_groups.items():
            aggregated.append({
                "role": role,
                "count": len(group),
                "agents": group[:3]  # Keep first 3 examples
            })
        
        return aggregated
    
    def _summarize_results(self, results):
        """Summarize verbose results"""
        summarized = {}
        
        for key, value in results.items():
            if isinstance(value, str) and len(value) > self.config.max_content_length:
                # Summarize long strings
                summarized[key] = {
                    "summary": value[:500] + "...",
                    "length": len(value),
                    "truncated": True
                }
            elif isinstance(value, list) and len(value) > 20:
                # Summarize long lists
                summarized[key] = {
                    "sample": value[:5],
                    "total_count": len(value),
                    "truncated": True
                }
            elif isinstance(value, dict):
                # Recursively summarize nested dicts
                summarized[key] = self._summarize_results(value)
            else:
                summarized[key] = value
        
        return summarized
    
    def _calculate_priority(self, data):
        """Calculate priority score for data"""
        score = 0.5  # Base score
        
        # Increase priority for successful operations
        if data.get("status") == "completed":
            score += 0.2
        
        # Increase priority for high-confidence results
        if data.get("confidence", 0) > 0.8:
            score += 0.1
        
        # Increase priority for production workflows
        if "production" in str(data.get("type", "")).lower():
            score += 0.2
        
        return min(score, 1.0)
    
    def _hash_content(self, content):
        """Generate hash for content deduplication"""
        return hashlib.md5(content.encode()).hexdigest()

async def test_payload_reduction():
    """Test the actual payload reduction achieved"""
    
    # Create a realistic large payload
    large_payload = {
        "id": "test_workflow_123",
        "name": "Production Workflow Test",
        "type": "Production",
        "status": "completed",
        "confidence": 0.95,
        "phases": [
            {
                "name": f"Phase {i}",
                "confidence": 0.3 if i % 3 == 0 else 0.9,  # Mix of low and high confidence
                "description": f"This is a detailed description for phase {i} " * 50,
                "metadata": {"index": i, "timestamp": f"2025-08-04T12:00:{i:02d}"}
            }
            for i in range(50)  # 50 phases
        ],
        "agents": ["agent1"] * 20 + ["agent2"] * 20 + ["agent3"] * 10,  # 50 agents with duplicates
        "results": {
            "long_output": "x" * 10000,  # 10KB of data
            "verbose_logs": ["Log entry " * 100 for _ in range(100)],  # 100 verbose logs
            "metrics": {
                "success": True,
                "execution_time": 12345,
                "memory_usage": 512,
                "api_calls": 42
            },
            "nested_data": {
                f"level_{i}": {
                    "data": "y" * 1000,
                    "metadata": {"index": i}
                }
                for i in range(20)
            }
        }
    }
    
    # Initialize filter
    filter_config = DataFilterConfig()
    data_filter = IntelligentDataFilter(filter_config)
    
    # Apply filtering
    filtered_payload = data_filter.filter_workflow_data(large_payload)
    
    # Calculate sizes
    original_size = len(json.dumps(large_payload))
    filtered_size = len(json.dumps(filtered_payload))
    reduction_percentage = ((original_size - filtered_size) / original_size) * 100
    
    print("📊 PAYLOAD REDUCTION TEST RESULTS")
    print("=" * 50)
    print(f"Original payload size: {original_size:,} bytes ({original_size/1024:.2f} KB)")
    print(f"Filtered payload size: {filtered_size:,} bytes ({filtered_size/1024:.2f} KB)")
    print(f"Reduction achieved: {reduction_percentage:.1f}%")
    print(f"Size reduced by: {(original_size - filtered_size):,} bytes")
    
    # Check specific reductions
    print("\n📉 DETAILED REDUCTIONS:")
    print(f"Original phases: {len(large_payload['phases'])}")
    print(f"Filtered phases: {len(filtered_payload['phases'])}")
    print(f"Original agents: {len(large_payload['agents'])}")
    print(f"Filtered agents: {len(filtered_payload['agents'])}")
    
    # Check if 70% reduction claim is accurate
    print("\n✅ VERIFICATION:")
    if reduction_percentage >= 70:
        print(f"✓ Claim of 70% reduction is VALID (achieved {reduction_percentage:.1f}%)")
    else:
        print(f"✗ Claim of 70% reduction is INVALID (only achieved {reduction_percentage:.1f}%)")
    
    return {
        "original_size": original_size,
        "filtered_size": filtered_size,
        "reduction_percentage": reduction_percentage,
        "claim_valid": reduction_percentage >= 70
    }

if __name__ == "__main__":
    result = asyncio.run(test_payload_reduction())