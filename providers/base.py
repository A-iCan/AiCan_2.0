from __future__ import annotations

import asyncio
import hashlib
import json
import os
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
from pathlib import Path


class LLMRequest(BaseModel):
    """Standard LLM request format."""
    model: str
    messages: List[Dict[str, str]]
    temperature: float = 0.7
    max_tokens: Optional[int] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class LLMResponse(BaseModel):
    """Standard LLM response format."""
    content: str
    model: str
    usage: Dict[str, int] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    cost_usd: Optional[float] = None


class LLMClient(ABC):
    """Base LLM client with record/replay and budget enforcement."""
    
    def __init__(
        self,
        name: str,
        record_enabled: bool = True,
        replay_enabled: bool = True,
        record_dir: str = "./cassettes",
        budget_enabled: bool = True,
        max_cost_usd: float = 100.0,
    ):
        self.name = name
        self.record_enabled = record_enabled
        self.replay_enabled = replay_enabled
        self.record_dir = Path(record_dir)
        self.budget_enabled = budget_enabled
        self.max_cost_usd = max_cost_usd
        self._total_cost = 0.0
        self._call_count = 0
        
        # Create record directory
        if self.record_enabled:
            self.record_dir.mkdir(parents=True, exist_ok=True)
    
    async def chat_completion(self, request: LLMRequest) -> LLMResponse:
        """Make chat completion with record/replay and budget checks."""
        self._call_count += 1
        
        # Check budget
        if self.budget_enabled and self._total_cost >= self.max_cost_usd:
            raise BudgetExceededError(
                f"Budget exceeded: ${self._total_cost:.4f} >= ${self.max_cost_usd:.4f}"
            )
        
        # Generate request signature for caching
        request_hash = self._generate_request_hash(request)
        cassette_path = self.record_dir / f"{self.name}_{request_hash}.json"
        
        # Try to replay from cassette
        if self.replay_enabled and cassette_path.exists():
            return await self._replay_from_cassette(cassette_path)
        
        # Make actual API call
        response = await self._make_request(request)
        
        # Track cost
        if response.cost_usd:
            self._total_cost += response.cost_usd
        
        # Record to cassette
        if self.record_enabled:
            await self._record_to_cassette(cassette_path, request, response)
        
        return response
    
    @abstractmethod
    async def _make_request(self, request: LLMRequest) -> LLMResponse:
        """Make actual API request."""
        pass
    
    @abstractmethod
    def _calculate_cost(self, request: LLMRequest, response: LLMResponse) -> float:
        """Calculate cost for the request/response."""
        pass
    
    def _generate_request_hash(self, request: LLMRequest) -> str:
        """Generate deterministic hash for request."""
        # Create a normalized version for hashing
        normalized = {
            "model": request.model,
            "messages": request.messages,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        content = json.dumps(normalized, sort_keys=True)
        return hashlib.md5(content.encode()).hexdigest()
    
    async def _record_to_cassette(
        self,
        cassette_path: Path,
        request: LLMRequest,
        response: LLMResponse
    ) -> None:
        """Record request/response to cassette file."""
        record = {
            "request": request.model_dump(),
            "response": response.model_dump(),
            "timestamp": datetime.utcnow().isoformat(),
            "provider": self.name,
        }
        
        with open(cassette_path, "w") as f:
            f.write(json.dumps(record, indent=2))
    
    async def _replay_from_cassette(self, cassette_path: Path) -> LLMResponse:
        """Replay response from cassette file."""
        with open(cassette_path, "r") as f:
            content = f.read()
            record = json.loads(content)
            return LLMResponse(**record["response"])
    
    def get_budget_status(self) -> Dict[str, Any]:
        """Get current budget status."""
        return {
            "provider": self.name,
            "total_cost_usd": self._total_cost,
            "max_cost_usd": self.max_cost_usd,
            "remaining_budget_usd": max(0, self.max_cost_usd - self._total_cost),
            "budget_exceeded": self._total_cost >= self.max_cost_usd,
            "call_count": self._call_count,
            "average_cost_per_call": self._total_cost / max(1, self._call_count),
        }
    
    def reset_budget(self) -> None:
        """Reset budget tracking."""
        self._total_cost = 0.0
        self._call_count = 0
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check."""
        return {
            "provider": self.name,
            "status": "healthy",
            "budget_status": self.get_budget_status(),
            "record_enabled": self.record_enabled,
            "replay_enabled": self.replay_enabled,
            "timestamp": datetime.utcnow().isoformat(),
        }


class BudgetExceededError(Exception):
    """Raised when provider budget is exceeded."""
    pass


class OpenAIProvider(LLMClient):
    """OpenAI provider implementation."""
    
    def __init__(self, api_key: str, **kwargs):
        super().__init__("openai", **kwargs)
        self.api_key = api_key
        self._pricing = {
            "gpt-4": {"input": 0.03, "output": 0.06},  # per 1K tokens
            "gpt-4-turbo": {"input": 0.01, "output": 0.03},
            "gpt-3.5-turbo": {"input": 0.0015, "output": 0.002},
        }
    
    async def _make_request(self, request: LLMRequest) -> LLMResponse:
        """Make OpenAI API request."""
        # This would use actual OpenAI client in production
        # For now, return a mock response
        return LLMResponse(
            content="Mock response from OpenAI",
            model=request.model,
            usage={"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
            cost_usd=self._calculate_cost_from_usage(request.model, 100, 50),
        )
    
    def _calculate_cost(self, request: LLMRequest, response: LLMResponse) -> float:
        """Calculate cost based on token usage."""
        usage = response.usage
        return self._calculate_cost_from_usage(
            request.model,
            usage.get("prompt_tokens", 0),
            usage.get("completion_tokens", 0)
        )
    
    def _calculate_cost_from_usage(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost from token usage."""
        if model not in self._pricing:
            return 0.0
        
        pricing = self._pricing[model]
        input_cost = (input_tokens / 1000) * pricing["input"]
        output_cost = (output_tokens / 1000) * pricing["output"]
        return input_cost + output_cost