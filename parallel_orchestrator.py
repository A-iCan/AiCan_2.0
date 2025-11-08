#!/usr/bin/env python3
"""
Parallel Orchestrator

Demonstrates capability-first routing with parallel execution across
Claude, Gemini, and ChatGPT subscriptions.

Authority: Standard Operating Procedure v24.1
Golden Signals: Latency, Error Rate, Throughput, Saturation
"""

import asyncio
import random
import time
import json
from typing import Dict, Any, List, Callable, Awaitable


# Fake provider clients (replace with real SDK calls)
async def run_claude(task: Dict[str, Any]) -> Dict[str, Any]:
    """Simulate Claude API call."""
    await asyncio.sleep(random.uniform(0.2, 0.6))
    return {"provider": "claude", "task_id": task["id"], "result": "completed"}


async def run_gemini(task: Dict[str, Any]) -> Dict[str, Any]:
    """Simulate Gemini API call."""
    await asyncio.sleep(random.uniform(0.2, 0.6))
    return {"provider": "gemini", "task_id": task["id"], "result": "completed"}


async def run_chatgpt(task: Dict[str, Any]) -> Dict[str, Any]:
    """Simulate ChatGPT API call."""
    await asyncio.sleep(random.uniform(0.2, 0.6))
    return {"provider": "chatgpt", "task_id": task["id"], "result": "completed"}


def pick_provider(task: Dict[str, Any]) -> Callable[[Dict[str, Any]], Awaitable[Dict[str, Any]]]:
    """
    Route task to optimal provider based on capability and complexity.
    
    Routing Strategy:
    - Type-based (capability): code → Claude, multimodal → Gemini
    - Complexity-based: <0.5 → Gemini, 0.5-0.8 → Claude, >0.8 → Claude Opus
    """
    task_type = task.get("type", "")
    complexity = task.get("complexity", 0.5)
    
    # Capability first
    if task_type == "code":
        return run_claude
    if task_type == "multimodal":
        return run_gemini
    
    # Complexity tie-breaker
    if complexity < 0.5:
        return run_gemini  # Fast, cheap
    elif complexity < 0.8:
        return run_claude  # Balanced
    else:
        return run_claude  # Premium (Opus in real implementation)


async def run_parallel(tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Execute tasks in parallel across providers.
    
    Returns results sorted by task ID (deterministic).
    """
    # Route and create coroutines
    coros = [pick_provider(task)(task) for task in tasks]
    
    # Execute in parallel
    results = await asyncio.gather(*coros, return_exceptions=False)
    
    # Deterministic merge (stable sort by task ID)
    return sorted(results, key=lambda r: r["task_id"])


def test_parallel_orchestrator():
    """Test parallel orchestrator with mixed workload."""
    
    print("=" * 70)
    print("PARALLEL ORCHESTRATOR TEST")
    print("=" * 70)
    print()
    
    # Generate mixed workload (12 tasks)
    tasks = []
    task_types = ["code", "multimodal", "research"]
    
    for i in range(12):
        tasks.append({
            "id": i,
            "type": task_types[i % 3],
            "complexity": (i % 10) / 10.0,
        })
    
    print(f"Tasks: {len(tasks)} (mixed types and complexity)")
    print()
    
    # Execute sequentially for baseline
    print("Baseline (Sequential Execution):")
    t0_seq = time.time()
    seq_results = []
    for task in tasks:
        provider_func = pick_provider(task)
        result = asyncio.run(provider_func(task))
        seq_results.append(result)
    elapsed_seq = time.time() - t0_seq
    print(f"  Time: {elapsed_seq:.3f}s")
    print()
    
    # Execute in parallel
    print("Optimized (Parallel Execution):")
    t0_par = time.time()
    par_results = asyncio.run(run_parallel(tasks))
    elapsed_par = time.time() - t0_par
    print(f"  Time: {elapsed_par:.3f}s")
    print()
    
    # Calculate speedup
    speedup = elapsed_seq / elapsed_par if elapsed_par > 0 else 0
    print("=" * 70)
    print(f"Speedup: {speedup:.2f}x")
    print(f"Target: ≥2.5x")
    print(f"Status: {'✅ PASS' if speedup >= 2.5 else '⚠️  Below target'}")
    print("=" * 70)
    print()
    
    # Provider distribution
    provider_counts = {}
    for result in par_results:
        provider = result["provider"]
        provider_counts[provider] = provider_counts.get(provider, 0) + 1
    
    print("Provider Distribution:")
    for provider, count in provider_counts.items():
        print(f"  {provider}: {count}/{len(tasks)} ({count/len(tasks)*100:.0f}%)")
    print()
    
    # Output full results
    output = {
        "results": par_results,
        "metrics": {
            "sequential_time_s": round(elapsed_seq, 3),
            "parallel_time_s": round(elapsed_par, 3),
            "speedup": round(speedup, 2),
            "provider_distribution": provider_counts,
        }
    }
    
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    test_parallel_orchestrator()

