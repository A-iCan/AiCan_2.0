from __future__ import annotations

import asyncio
import hashlib
import json
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel


class LLMRequest(BaseModel):
    """Request to an LLM provider."""
    model: str
    messages: List[Dict[str, str]]
    max_tokens: Optional[int] = None
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    metadata: Dict[str, Any] = {}


class LLMResponse(BaseModel):
    """Response from an LLM provider."""
    content: str
    model: str
    usage: Dict[str, int] = {}  # tokens_used, etc.
    metadata: Dict[str, Any] = {}


@dataclass
class BudgetLimits:
    """Budget limits for LLM usage."""
    max_tokens_per_hour: Optional[int] = None
    max_cost_per_hour: Optional[float] = None
    max_requests_per_hour: Optional[int] = None


class BudgetExceededError(Exception):
    """Raised when budget limits are exceeded."""
    pass


class LLMClient(ABC):
    """Abstract base class for LLM providers."""
    
    def __init__(self, model: str, api_key: str = ""):
        self.model = model
        self.api_key = api_key
    
    @abstractmethod
    async def chat_completion(self, request: LLMRequest) -> LLMResponse:
        """Send a chat completion request."""
        pass
    
    @abstractmethod
    def get_cost_per_token(self, model: str) -> float:
        """Get cost per token for a model in USD."""
        pass


class RecordReplayClient:
    """Client that can record and replay LLM interactions."""
    
    def __init__(
        self, 
        client: LLMClient, 
        recording_dir: str = "llm_recordings",
        mode: str = "live"  # "live", "record", "replay"
    ):
        self.client = client
        self.recording_dir = Path(recording_dir)
        self.mode = mode
        self.recording_dir.mkdir(exist_ok=True)
        
        # Budget tracking
        self.budget_limits: Optional[BudgetLimits] = None
        self.usage_tracker = {
            "tokens_used": 0,
            "cost_accumulated": 0.0,
            "requests_made": 0
        }
    
    def set_budget_limits(self, limits: BudgetLimits) -> None:
        """Set budget limits for this client."""
        self.budget_limits = limits
    
    def _check_budget(self, estimated_tokens: int, model: str) -> None:
        """Check if request would exceed budget limits."""
        if not self.budget_limits:
            return
        
        # Check token limit
        if self.budget_limits.max_tokens_per_hour:
            if self.usage_tracker["tokens_used"] + estimated_tokens > self.budget_limits.max_tokens_per_hour:
                raise BudgetExceededError("Token limit exceeded")
        
        # Check cost limit
        if self.budget_limits.max_cost_per_hour:
            estimated_cost = estimated_tokens * self.client.get_cost_per_token(model)
            if self.usage_tracker["cost_accumulated"] + estimated_cost > self.budget_limits.max_cost_per_hour:
                raise BudgetExceededError("Cost limit exceeded")
        
        # Check request limit
        if self.budget_limits.max_requests_per_hour:
            if self.usage_tracker["requests_made"] >= self.budget_limits.max_requests_per_hour:
                raise BudgetExceededError("Request limit exceeded")
    
    def _get_recording_path(self, request: LLMRequest) -> Path:
        """Generate a deterministic path for recording based on request content."""
        # Create a hash of the request for deterministic replay
        request_str = json.dumps({
            "model": request.model,
            "messages": request.messages,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
            "top_p": request.top_p
        }, sort_keys=True)
        
        request_hash = hashlib.md5(request_str.encode()).hexdigest()
        return self.recording_dir / f"{request.model}_{request_hash}.json"
    
    async def _save_recording(self, request: LLMRequest, response: LLMResponse) -> None:
        """Save request/response pair for replay."""
        recording_path = self._get_recording_path(request)
        
        recording_data = {
            "request": request.model_dump(),
            "response": response.model_dump()
        }
        
        with open(recording_path, "w") as f:
            json.dump(recording_data, f, indent=2)
    
    async def _load_recording(self, request: LLMRequest) -> Optional[LLMResponse]:
        """Load recorded response for a request."""
        recording_path = self._get_recording_path(request)
        
        if not recording_path.exists():
            return None
        
        with open(recording_path, "r") as f:
            recording_data = json.load(f)
        
        return LLMResponse(**recording_data["response"])
    
    def _update_usage_tracking(self, response: LLMResponse) -> None:
        """Update usage tracking with response data."""
        tokens_used = response.usage.get("total_tokens", 0)
        self.usage_tracker["tokens_used"] += tokens_used
        self.usage_tracker["requests_made"] += 1
        
        cost = tokens_used * self.client.get_cost_per_token(response.model)
        self.usage_tracker["cost_accumulated"] += cost
    
    async def chat_completion(self, request: LLMRequest) -> LLMResponse:
        """Send chat completion with recording/replay support."""
        # Estimate tokens for budget checking (rough estimate)
        estimated_tokens = sum(len(msg.get("content", "")) for msg in request.messages) // 4
        self._check_budget(estimated_tokens, request.model)
        
        # Handle replay mode
        if self.mode == "replay":
            recorded_response = await self._load_recording(request)
            if recorded_response:
                self._update_usage_tracking(recorded_response)
                return recorded_response
            else:
                raise Exception(f"No recording found for request in replay mode")
        
        # Make live request
        response = await self.client.chat_completion(request)
        self._update_usage_tracking(response)
        
        # Save recording if in record mode
        if self.mode == "record":
            await self._save_recording(request, response)
        
        return response
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """Get current usage statistics."""
        return self.usage_tracker.copy()
    
    def reset_usage_tracking(self) -> None:
        """Reset usage tracking counters."""
        self.usage_tracker = {
            "tokens_used": 0,
            "cost_accumulated": 0.0,
            "requests_made": 0
        }


class MockLLMClient(LLMClient):
    """Mock LLM client for testing."""
    
    def __init__(self, model: str = "mock-gpt", delay: float = 0.1):
        super().__init__(model, "mock-api-key")
        self.delay = delay
    
    async def chat_completion(self, request: LLMRequest) -> LLMResponse:
        """Mock chat completion with configurable delay."""
        if self.delay > 0:
            await asyncio.sleep(self.delay)
        
        # Generate a simple mock response
        last_message = request.messages[-1] if request.messages else {"content": ""}
        mock_content = f"Mock response to: {last_message.get('content', '')[:50]}..."
        
        return LLMResponse(
            content=mock_content,
            model=request.model,
            usage={"total_tokens": 100, "prompt_tokens": 50, "completion_tokens": 50},
            metadata={"mock": True}
        )
    
    def get_cost_per_token(self, model: str) -> float:
        """Mock cost per token."""
        return 0.00002  # $0.00002 per token