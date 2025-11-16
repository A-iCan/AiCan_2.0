"""
AiCan Agent Runtime
===================

Production-ready autonomous agent runtime infrastructure.

Components:
- llm_client: Unified LLM interface (Claude, OpenAI, Gemini)
- agent_registry: Declarative agent configuration
- job_queue: Redis-based job queue with priorities
- agent_worker: Long-running worker process
"""

__version__ = "1.0.0"

from .llm_client import LLMClient, LLMResponse, LLMUsage
from .agent_registry import AgentRegistry, AgentConfig
from .job_queue import JobQueue, Job

__all__ = [
    "LLMClient",
    "LLMResponse",
    "LLMUsage",
    "AgentRegistry",
    "AgentConfig",
    "JobQueue",
    "Job",
]
