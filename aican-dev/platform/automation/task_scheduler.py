#!/usr/bin/env python3
import asyncio
import json
import subprocess
import time
from datetime import datetime

import psutil


class ResourceAwareScheduler:
    def __init__(self, max_parallel=2):
        self.max_parallel = max_parallel
        self.running_tasks = []
        self.task_queue = []

    def check_resources(self):
        cpu_percent = psutil.cpu_percent(interval=1)
        memory_percent = psutil.virtual_memory().percent

        # Conservative thresholds for stability
        cpu_ok = cpu_percent < 80
        memory_ok = memory_percent < 85

        return cpu_ok and memory_ok

    async def run_ml_optimization_demo(self):
        print(
            f"[{datetime.now().strftime('%H:%M:%S')}] 🧠 Starting ML optimization demo..."
        )

        tasks = [
            "python3 ml_workflow_optimizer.py",
            "python3 advanced_workflow_orchestrator.py",
        ]

        for task in tasks:
            if len(self.running_tasks) >= self.max_parallel:
                print(
                    f"[{datetime.now().strftime('%H:%M:%S')}] ⏳ Queue full, waiting..."
                )
                await asyncio.sleep(5)
                continue

            if not self.check_resources():
                print(
                    f"[{datetime.now().strftime('%H:%M:%S')}] 🔥 Resources constrained, delaying..."
                )
                await asyncio.sleep(10)
                continue

            print(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ Executing: {task}")
            proc = await asyncio.create_subprocess_shell(
                task, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )

            self.running_tasks.append(proc)
            await asyncio.sleep(2)  # Brief delay between starts

        # Wait for completion
        for proc in self.running_tasks:
            await proc.wait()

        print(f"[{datetime.now().strftime('%H:%M:%S')}] 🎉 All ML tasks completed!")


if __name__ == "__main__":
    scheduler = ResourceAwareScheduler(max_parallel=2)
    asyncio.run(scheduler.run_ml_optimization_demo())
