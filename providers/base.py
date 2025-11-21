from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from typing import Any, Dict, Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential_jitter, retry_if_exception_type

from config.settings import settings
from observability.metrics import TOKENS, COST, PROVIDER_ERRORS


class ProviderError(Exception): ...


class ProviderRateLimit(ProviderError): ...


class ProviderServerError(ProviderError): ...


class ProviderContentFiltered(ProviderError): ...


class ProviderBudgetExceeded(ProviderError): ...


class LLMClient:
    """Base LLM client interface."""

    def __init__(self, api_key=None):
        self.api_key = api_key

    async def call(self, request: LLMRequest) -> LLMResponse:
        """Make an LLM call."""
        raise NotImplementedError


class OpenAIProvider(LLMClient):
    """OpenAI provider implementation."""

    def __init__(self, api_key=None):
        super().__init__(api_key=api_key)
        self.model_name = "gpt-4"

    async def call(self, request: LLMRequest) -> LLMResponse:
        """Make an OpenAI API call."""
        return LLMResponse(
            content="",
            tokens_in=0,
            tokens_out=0,
            model=self.model_name,
            raw={}
        )


@dataclass
class LLMRequest:
    model: str
    messages: list[dict[str, str]]
    temperature: float = 0.2
    max_tokens: int = 1024
    stream: bool = False
    extra: Dict[str, Any] | None = None


@dataclass
class LLMResponse:
    content: str
    tokens_in: int
    tokens_out: int
    model: str
    raw: Dict[str, Any]


def _cassette_key(req: LLMRequest) -> str:
    h = hashlib.sha256()
    h.update(req.model.encode())
    h.update(json.dumps(req.messages, sort_keys=True).encode())
    h.update(str(req.temperature).encode())
    h.update(str(req.max_tokens).encode())
    return h.hexdigest()


def _cassette_path(key: str) -> str:
    os.makedirs(settings.provider_cassette_path, exist_ok=True)
    return os.path.join(settings.provider_cassette_path, f"{key}.json")


class Budget:
    def __init__(self, tokens: int, cost_usd: float):
        self.tokens_remaining = tokens
        self.cost_remaining = cost_usd

    def check_and_debit(self, tokens_in: int, tokens_out: int, cost_usd: float) -> None:
        if tokens_in + tokens_out > self.tokens_remaining or cost_usd > self.cost_remaining:
            raise ProviderBudgetExceeded("Budget exhausted")
        self.tokens_remaining -= tokens_in + tokens_out
        self.cost_remaining -= cost_usd


class LLMClient:
    def __init__(
        self,
        api_base: str = "https://api.openai.com/v1",
        model_pricing: Dict[str, Dict[str, float]] | None = None,
    ):
        self.api_base = api_base
        self.client = httpx.AsyncClient(timeout=30.0)
        # USD per 1K tokens (example values)
        self.pricing = model_pricing or {"gpt-4o-mini": {"in": 0.00015, "out": 0.0006}}
        self.budget = Budget(settings.run_token_budget, settings.run_cost_budget_usd)

    async def close(self) -> None:
        await self.client.aclose()

    def _estimate_cost(self, model: str, tokens_in: int, tokens_out: int) -> float:
        p = self.pricing.get(model, {"in": 0.0001, "out": 0.0004})
        return (tokens_in / 1000.0) * p["in"] + (tokens_out / 1000.0) * p["out"]

    def _record(self, key: str, resp: LLMResponse) -> None:
        path = _cassette_path(key)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(resp.raw, f)

    def _replay(self, key: str) -> Optional[Dict[str, Any]]:
        path = _cassette_path(key)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    @retry(
        reraise=True,
        stop=stop_after_attempt(5),
        wait=wait_exponential_jitter(initial=0.5, max=8),
        retry=retry_if_exception_type((ProviderRateLimit, ProviderServerError)),
    )
    async def complete(self, req: LLMRequest) -> LLMResponse:
        key = _cassette_key(req)
        mode = settings.provider_mode

        if mode == "replay":
            raw = self._replay(key)
            if raw is None:
                raise ProviderError(f"No cassette found for key {key}")
            return LLMResponse(
                content=raw["content"],
                tokens_in=raw["tokens_in"],
                tokens_out=raw["tokens_out"],
                model=raw.get("model", req.model),
                raw=raw,
            )

        if mode == "record":
            resp = await self._live_call(req)
            self._record(key, resp)
            return resp

        # live
        return await self._live_call(req)

    async def _live_call(self, req: LLMRequest) -> LLMResponse:
        # Example: OpenAI Chat Completions format
        headers = {"Authorization": f"Bearer {os.getenv('OPENAI_API_KEY', '')}"}
        payload = {
            "model": req.model,
            "messages": req.messages,
            "temperature": req.temperature,
            "max_tokens": req.max_tokens,
            "stream": False,
        }

        try:
            r = await self.client.post(
                f"{self.api_base}/chat/completions", headers=headers, json=payload
            )
        except httpx.TransportError as e:
            PROVIDER_ERRORS.labels(type="transport", model=req.model).inc()
            raise ProviderServerError(str(e)) from e

        if r.status_code == 429:
            PROVIDER_ERRORS.labels(type="429", model=req.model).inc()
            raise ProviderRateLimit(r.text)
        if r.status_code >= 500:
            PROVIDER_ERRORS.labels(type="5xx", model=req.model).inc()
            raise ProviderServerError(r.text)
        if r.status_code >= 400:
            PROVIDER_ERRORS.labels(type="4xx", model=req.model).inc()
            raise ProviderError(r.text)

        data = r.json()
        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {"prompt_tokens": 0, "completion_tokens": 0})
        tokens_in, tokens_out = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)

        est_cost = self._estimate_cost(req.model, tokens_in, tokens_out)
        self.budget.check_and_debit(tokens_in, tokens_out, est_cost)
        TOKENS.labels(direction="in", model=req.model).inc(tokens_in)
        TOKENS.labels(direction="out", model=req.model).inc(tokens_out)
        COST.labels(model=req.model).inc(est_cost)

        raw = {
            "content": content,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "model": req.model,
            "usage": usage,
        }
        return LLMResponse(
            content=content, tokens_in=tokens_in, tokens_out=tokens_out, model=req.model, raw=raw
        )
