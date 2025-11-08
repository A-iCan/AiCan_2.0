#!/usr/bin/env python3
"""Test parallel orchestrator with sample batch."""

import asyncio
import json
from parallel_exec_orchestrator import run_batch, Batch, Task

async def test():
    # Create mixed batch (12 tasks)
    tasks = []
    providers = ["claude", "google", "openai"]
    
    for i in range(12):
        tasks.append(Task(
            id=f"task-{i:03d}",
            provider=providers[i % 3],
            payload={"test": f"task {i}"}
        ))
    
    batch = Batch(
        tasks=tasks,
        max_concurrency=6,
        queue_size=32,
        timeout_seconds=30.0
    )
    
    print("=" * 70)
    print("PARALLEL ORCHESTRATOR TEST (Production Framework)")
    print("=" * 70)
    print(f"\nTasks: {len(tasks)}")
    print(f"Concurrency: {batch.max_concurrency}")
    print(f"Queue size: {batch.queue_size}")
    print()
    
    import time
    start = time.perf_counter()
    results = await run_batch(batch)
    elapsed = time.perf_counter() - start
    
    print(f"Completed: {len(results)}/{len(tasks)} tasks")
    print(f"Time: {elapsed:.3f}s")
    print(f"Throughput: {len(results)/elapsed:.2f} tasks/sec")
    print()
    
    # Provider distribution
    provider_counts = {}
    for r in results:
        p = r["provider"]
        provider_counts[p] = provider_counts.get(p, 0) + 1
    
    print("Provider Distribution:")
    for provider, count in sorted(provider_counts.items()):
        print(f"  {provider}: {count}/{len(tasks)} ({count/len(tasks)*100:.0f}%)")
    
    print("\n" + "=" * 70)
    print("✅ TEST COMPLETE")
    print("=" * 70)
    
    return {
        "tasks_completed": len(results),
        "elapsed_seconds": round(elapsed, 3),
        "throughput_per_sec": round(len(results)/elapsed, 2),
        "provider_distribution": provider_counts,
    }

if __name__ == "__main__":
    result = asyncio.run(test())
    print("\nMetrics:")
    print(json.dumps(result, indent=2))
