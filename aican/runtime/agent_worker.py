"""
Agent Worker
============

Long-running worker that executes agent jobs.
"""

import asyncio
import signal
import sys
from typing import Dict, Any
from datetime import datetime

from aican.runtime.agent_registry import AgentRegistry
from aican.runtime.job_queue import JobQueue, Job
from aican.runtime.llm_client import LLMClient

class AgentWorker:
    """Agent job executor"""

    def __init__(self, registry: AgentRegistry, queue: JobQueue):
        self.registry = registry
        self.queue = queue
        self.running = False

    async def start(self):
        """Start worker loop"""
        self.running = True
        print("Agent Worker starting...")

        # Setup signal handlers
        signal.signal(signal.SIGINT, self._handle_shutdown)
        signal.signal(signal.SIGTERM, self._handle_shutdown)

        while self.running:
            try:
                # Get next job
                job = self.queue.dequeue()

                if job:
                    print(f"Processing job {job.id} for agent {job.agent_id}")
                    await self.execute_job(job)
                else:
                    # No jobs, sleep briefly
                    await asyncio.sleep(1)

            except Exception as e:
                print(f"Worker error: {e}")
                await asyncio.sleep(5)

        print("Agent Worker stopped")

    async def execute_job(self, job: Job) -> Dict[str, Any]:
        """Execute a single job"""
        start_time = datetime.utcnow()

        try:
            # Get agent config
            config = self.registry.get(job.agent_id)
            if not config:
                raise ValueError(f"Agent not found: {job.agent_id}")

            # Instantiate agent
            agent = self.registry.instantiate(job.agent_id)

            # Execute
            result = await agent.execute(
                messages=job.input_messages,
                context=job.input_context
            )

            duration = (datetime.utcnow() - start_time).total_seconds()

            print(f"Job {job.id} completed in {duration:.2f}s")

            return {
                "job_id": job.id,
                "status": "completed",
                "result": result,
                "duration_seconds": duration
            }

        except Exception as e:
            duration = (datetime.utcnow() - start_time).total_seconds()
            print(f"Job {job.id} failed after {duration:.2f}s: {e}")

            return {
                "job_id": job.id,
                "status": "failed",
                "error": str(e),
                "duration_seconds": duration
            }

    def _handle_shutdown(self, signum, frame):
        """Graceful shutdown"""
        print(f"Shutdown signal received: {signum}")
        self.running = False


# CLI entry point
async def main():
    """Run worker"""
    registry = AgentRegistry()
    queue = JobQueue()

    worker = AgentWorker(registry, queue)
    await worker.start()

if __name__ == "__main__":
    asyncio.run(main())
