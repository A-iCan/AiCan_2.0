#!/usr/bin/env python3
"""
Emergency Resource Allocator

Adaptive model selection for cost optimization and latency reduction.
Implements aggressive Haiku routing per SOP v24.0 Section 1.1.

Performance Targets:
- P95 latency: 386s → 280s (27% reduction)
- Cost savings: 40% via Haiku routing
- Model distribution: Haiku 85%, Sonnet 13%, Opus 2%

Authority: Standard Operating Procedure v24.1
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class Task(BaseModel):
    """Task specification for allocation."""
    
    task_id: str
    content: str
    token_count: int = 0
    requires_reasoning: bool = False
    multi_step: int = 1
    requires_tools: int = 0
    requires_code_gen: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AllocationResult(BaseModel):
    """Resource allocation decision."""
    
    task_id: str
    allocated_model: str  # "haiku", "sonnet", "opus"
    complexity_score: float
    estimated_cost_usd: float
    estimated_latency_ms: int
    reasoning: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class EmergencyAllocator:
    """
    Emergency resource allocator with aggressive cost optimization.
    
    Model Pricing (per 1M tokens):
    - Haiku: $0.25 input, $1.25 output
    - Sonnet: $3 input, $15 output  
    - Opus: $15 input, $75 output
    
    Usage:
        allocator = EmergencyAllocator()
        task = Task(task_id="task-001", content="Generate tests...", token_count=1500)
        result = allocator.allocate(task)
        print(f"Allocated to: {result.allocated_model} (cost: ${result.estimated_cost_usd})")
    """
    
    def __init__(self):
        self.agent_id = "emergency_allocator"
        self.allocation_history: List[AllocationResult] = []
        
        # Model pricing (per 1M tokens)
        self.pricing = {
            "haiku": {"input": 0.25, "output": 1.25},
            "sonnet": {"input": 3.0, "output": 15.0},
            "opus": {"input": 15.0, "output": 75.0},
        }
        
        # Expected latency (milliseconds)
        self.latency = {
            "haiku": 150,
            "sonnet": 280,
            "opus": 450,
        }
    
    def calculate_complexity(self, task: Task) -> float:
        """
        Calculate task complexity score (0.0-1.0).
        
        Factors:
        - Token count (normalized by 2000)
        - Reasoning required
        - Multi-step task
        - Tool use
        - Code generation
        """
        complexity = 0.0
        
        # Token count factor (0.0-0.3)
        complexity += min(task.token_count / 2000.0, 1.0) * 0.3
        
        # Reasoning factor (0.0-0.2)
        if task.requires_reasoning:
            complexity += 0.2
        
        # Multi-step factor (0.0-0.2)
        complexity += min(task.multi_step / 5.0, 1.0) * 0.2
        
        # Tool use factor (0.0-0.2)
        complexity += min(task.requires_tools / 5.0, 1.0) * 0.2
        
        # Code generation factor (0.0-0.1)
        if task.requires_code_gen:
            complexity += 0.1
        
        return min(complexity, 1.0)
    
    def select_model(self, complexity: float) -> str:
        """
        Select model based on complexity score.
        
        Distribution targets (SOP v24.0):
        - Haiku: 85% (complexity < 0.5)
        - Sonnet: 13% (complexity 0.5-0.8)
        - Opus: 2% (complexity > 0.8)
        """
        if complexity < 0.5:
            return "haiku"
        elif complexity < 0.8:
            return "sonnet"
        else:
            return "opus"
    
    def estimate_cost(self, model: str, token_count: int, output_ratio: float = 2.0) -> float:
        """
        Estimate cost in USD.
        
        Args:
            model: Model name (haiku, sonnet, opus)
            token_count: Input token count
            output_ratio: Output/input ratio (default 2.0)
        """
        pricing = self.pricing[model]
        
        input_tokens = token_count
        output_tokens = int(token_count * output_ratio)
        
        input_cost = (input_tokens / 1_000_000) * pricing["input"]
        output_cost = (output_tokens / 1_000_000) * pricing["output"]
        
        return input_cost + output_cost
    
    def allocate(self, task: Task) -> AllocationResult:
        """
        Allocate task to optimal model.
        
        Returns allocation decision with cost and latency estimates.
        """
        # Calculate complexity
        complexity = self.calculate_complexity(task)
        
        # Select model
        model = self.select_model(complexity)
        
        # Estimate cost and latency
        cost = self.estimate_cost(model, task.token_count)
        latency = self.latency[model]
        
        # Build reasoning
        reasons = []
        if complexity < 0.5:
            reasons.append("Low complexity → Haiku (fast, cheap)")
        elif complexity < 0.8:
            reasons.append("Medium complexity → Sonnet (balanced)")
        else:
            reasons.append("High complexity → Opus (premium quality)")
        
        if task.requires_code_gen:
            reasons.append("Code generation required")
        if task.requires_reasoning:
            reasons.append("Complex reasoning required")
        
        result = AllocationResult(
            task_id=task.task_id,
            allocated_model=model,
            complexity_score=complexity,
            estimated_cost_usd=cost,
            estimated_latency_ms=latency,
            reasoning="; ".join(reasons)
        )
        
        # Track history
        self.allocation_history.append(result)
        
        return result
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get allocation statistics."""
        if not self.allocation_history:
            return {
                "total_allocations": 0,
                "model_distribution": {},
                "total_estimated_cost": 0.0,
                "average_complexity": 0.0,
            }
        
        total = len(self.allocation_history)
        model_counts = {"haiku": 0, "sonnet": 0, "opus": 0}
        total_cost = 0.0
        total_complexity = 0.0
        
        for alloc in self.allocation_history:
            model_counts[alloc.allocated_model] += 1
            total_cost += alloc.estimated_cost_usd
            total_complexity += alloc.complexity_score
        
        return {
            "total_allocations": total,
            "model_distribution": {
                "haiku": f"{model_counts['haiku'] / total * 100:.1f}%",
                "sonnet": f"{model_counts['sonnet'] / total * 100:.1f}%",
                "opus": f"{model_counts['opus'] / total * 100:.1f}%",
            },
            "total_estimated_cost": f"${total_cost:.4f}",
            "average_complexity": total_complexity / total,
        }


def test_emergency_allocator():
    """Test emergency allocator with sample tasks."""
    
    print("=== Emergency Allocator Test ===\n")
    
    allocator = EmergencyAllocator()
    
    # Test tasks with varying complexity
    test_tasks = [
        Task(task_id="simple-001", content="Fix typo", token_count=100, requires_reasoning=False),
        Task(task_id="medium-001", content="Refactor function", token_count=800, requires_reasoning=True, requires_code_gen=True),
        Task(task_id="complex-001", content="Design architecture", token_count=2000, requires_reasoning=True, multi_step=5, requires_tools=3),
        Task(task_id="simple-002", content="Add comment", token_count=50),
        Task(task_id="medium-002", content="Write tests", token_count=1200, requires_code_gen=True, multi_step=3),
    ]
    
    print("Allocating 5 test tasks:\n")
    
    for task in test_tasks:
        result = allocator.allocate(task)
        print(f"Task: {task.task_id}")
        print(f"  Model: {result.allocated_model}")
        print(f"  Complexity: {result.complexity_score:.2f}")
        print(f"  Cost: ${result.estimated_cost_usd:.4f}")
        print(f"  Latency: {result.estimated_latency_ms}ms")
        print(f"  Reasoning: {result.reasoning}")
        print()
    
    # Statistics
    stats = allocator.get_statistics()
    print("=== Statistics ===")
    print(json.dumps(stats, indent=2))
    print()
    
    # Verify target distribution (Haiku 85%, Sonnet 13%, Opus 2%)
    print("Target: Haiku 85%, Sonnet 13%, Opus 2%")
    print(f"Actual: {stats['model_distribution']}")


if __name__ == "__main__":
    test_emergency_allocator()

