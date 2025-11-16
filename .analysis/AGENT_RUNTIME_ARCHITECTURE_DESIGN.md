# AiCan Agent Runtime Architecture Design
**Date**: 2025-11-15
**Version**: 1.0.0
**Status**: Ready for Implementation
**Validation**: Zero Regression + Scientific Method

---

## EXECUTIVE SUMMARY

This document defines the production-ready Agent Runtime architecture for AiCan, enabling autonomous, persistent agents with zero regression to existing systems.

**Key Principles**:
1. **Zero Regression**: Existing 40+ agents continue to work unchanged
2. **Scientific Validation**: H0M + KIO framework for every component
3. **Incremental Migration**: Gradual rollout with rollback capability
4. **Production-Grade**: Based on Google, AWS, Microsoft, Salesforce patterns

**Timeline**: 4 weeks to production deployment

---

## 1. SYSTEM ARCHITECTURE

### 1.1 High-Level Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        EVENT SOURCES                             │
├─────────────────┬────────────────┬───────────────┬──────────────┤
│   CRON/Schedule │   Webhooks     │  Bus Messages │  Direct API  │
└────────┬────────┴────────┬───────┴──────┬────────┴──────┬───────┘
         │                 │               │               │
         └─────────────────┴───────────────┴───────────────┘
                                  ↓
         ┌────────────────────────────────────────────────────┐
         │          JOB QUEUE (Redis Queue)                   │
         │  - Priority queues (P0-P3)                         │
         │  - Retry logic with exponential backoff            │
         │  - Dead letter queue                               │
         └──────────────────┬─────────────────────────────────┘
                            ↓
         ┌────────────────────────────────────────────────────┐
         │       AGENT WORKER RUNTIME (Long-running)          │
         │  ┌──────────────────────────────────────────────┐  │
         │  │  1. Poll for jobs                            │  │
         │  │  2. Load agent from registry                 │  │
         │  │  3. Execute via orchestrator                 │  │
         │  │  4. Apply guardrails                         │  │
         │  │  5. Record metrics & traces                  │  │
         │  │  6. Save state                               │  │
         │  │  7. Emit results                             │  │
         │  └──────────────────────────────────────────────┘  │
         └──────────┬────────────────┬───────────────┬────────┘
                    │                │               │
                    ↓                ↓               ↓
         ┌──────────────┐  ┌──────────────┐  ┌─────────────┐
         │ ORCHESTRATOR │  │  LLM CLIENT  │  │   TOOLS     │
         │   (Existing) │  │  (Unified)   │  │  EXECUTOR   │
         │              │  │              │  │             │
         │ • 5 strategies│ │ • Claude     │  │ • 50+ tools │
         │ • Tu approval │  │ • OpenAI     │  │ • MCP       │
         │ • Workflows  │  │ • Gemini     │  │ • Sandbox   │
         └──────┬───────┘  └──────┬───────┘  └──────┬──────┘
                │                 │                  │
                └─────────────────┴──────────────────┘
                                  ↓
         ┌────────────────────────────────────────────────────┐
         │           STATE & PERSISTENCE                      │
         │  ┌─────────────┬──────────────┬─────────────────┐  │
         │  │ PostgreSQL  │  pgvector    │  Redis Cache    │  │
         │  │             │              │                 │  │
         │  │ • Jobs      │  • RAG       │  • Sessions     │  │
         │  │ • Steps     │  • Memories  │  • Temp state   │  │
         │  │ • Metrics   │  • Knowledge │  • Rate limits  │  │
         │  └─────────────┴──────────────┴─────────────────┘  │
         └────────────────────────────────────────────────────┘
                                  ↓
         ┌────────────────────────────────────────────────────┐
         │         OBSERVABILITY & SECURITY                   │
         │  ┌──────────────┬──────────────┬────────────────┐  │
         │  │ Prometheus   │  Jaeger      │  Guardrails    │  │
         │  │ Grafana      │  OpenTelemetry│  Secrets Mgr  │  │
         │  └──────────────┴──────────────┴────────────────┘  │
         └────────────────────────────────────────────────────┘
                                  ↓
         ┌────────────────────────────────────────────────────┐
         │         BACKWARD COMPATIBILITY LAYER               │
         │  • JSONL Bus (read/write for coordination)         │
         │  • Direct agent instantiation (existing code)      │
         │  • Existing orchestrator API                       │
         └────────────────────────────────────────────────────┘
```

### 1.2 Component Responsibilities

| Component | Responsibility | Technology |
|-----------|---------------|------------|
| **Job Queue** | Persist jobs, priority handling, retry logic | Redis Queue (RQ) |
| **Agent Worker** | Long-running process, polls queue, executes agents | Python asyncio |
| **Agent Registry** | Declarative agent configs, discovery | YAML + Python |
| **LLM Client** | Unified interface to Claude/OpenAI/Gemini | Python SDK wrappers |
| **Orchestrator** | Execute workflows, strategies, Tu approval | Existing AiCanOrchestrator |
| **Tool Executor** | Safe tool execution, sandbox, permissions | Existing + MCP |
| **State Manager** | Persist state, sessions, memory | PostgreSQL + Redis |
| **Vector Store** | RAG, semantic search, knowledge base | pgvector |
| **Metrics** | Collect, store, visualize metrics | Prometheus + Grafana |
| **Tracing** | Distributed traces, debugging | OpenTelemetry + Jaeger |
| **Guardrails** | Input/output validation, safety | Custom + LLM-based |
| **Secrets** | API keys, credentials | Environment vars + Vault |

---

## 2. DATA MODEL

### 2.1 PostgreSQL Schema

```sql
-- ==================================================
-- JOBS & EXECUTION
-- ==================================================

CREATE TABLE agents (
    id VARCHAR(255) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    class_path VARCHAR(500) NOT NULL,  -- aican.agents.product_agent_h59.ProductAgentH59
    llm_provider VARCHAR(50),           -- anthropic, openai, google
    llm_model VARCHAR(100),             -- claude-3-opus, gpt-4o, gemini-1.5-pro
    tools TEXT[],                       -- {gmail, notion, sheets}
    enabled BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    config JSONB DEFAULT '{}'           -- Additional config
);

CREATE TABLE triggers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id VARCHAR(255) NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    trigger_type VARCHAR(50) NOT NULL,  -- cron, webhook, bus_event, manual
    schedule VARCHAR(100),               -- Cron expression (if cron)
    event_pattern VARCHAR(255),          -- Bus event pattern (if bus_event)
    webhook_url VARCHAR(500),            -- Webhook URL (if webhook)
    enabled BOOLEAN DEFAULT TRUE,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_triggers_agent ON triggers(agent_id);
CREATE INDEX idx_triggers_enabled ON triggers(enabled) WHERE enabled = TRUE;

CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id VARCHAR(255) NOT NULL REFERENCES agents(id),
    trigger_id UUID REFERENCES triggers(id),
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    -- Status: pending, in_progress, completed, failed, cancelled
    priority INTEGER DEFAULT 2,    -- 0=P0 (critical), 1=P1, 2=P2, 3=P3 (low)

    -- Input/Output
    input_messages JSONB NOT NULL,
    input_context JSONB DEFAULT '{}',
    output_result JSONB,
    error_message TEXT,
    error_stack_trace TEXT,

    -- Limits & Constraints
    max_tokens INTEGER DEFAULT 2048,
    max_steps INTEGER DEFAULT 10,
    timeout_seconds INTEGER DEFAULT 300,

    -- Retry logic
    retry_count INTEGER DEFAULT 0,
    max_retries INTEGER DEFAULT 3,
    next_retry_at TIMESTAMPTZ,

    -- Tracking
    correlation_id VARCHAR(255),
    idempotency_key VARCHAR(255) UNIQUE,
    parent_job_id UUID REFERENCES jobs(id),

    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ,

    -- Metadata
    metadata JSONB DEFAULT '{}'
);

CREATE INDEX idx_jobs_status ON jobs(status);
CREATE INDEX idx_jobs_agent_id ON jobs(agent_id);
CREATE INDEX idx_jobs_priority_created ON jobs(priority, created_at) WHERE status = 'pending';
CREATE INDEX idx_jobs_correlation_id ON jobs(correlation_id);
CREATE INDEX idx_jobs_next_retry ON jobs(next_retry_at) WHERE status = 'failed' AND retry_count < max_retries;

CREATE TABLE job_steps (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    step_index INTEGER NOT NULL,
    step_type VARCHAR(100),        -- llm_call, tool_execution, decision, handoff

    -- LLM details (if llm_call)
    llm_provider VARCHAR(50),
    llm_model VARCHAR(100),
    prompt TEXT,
    response TEXT,

    -- Tool details (if tool_execution)
    tool_name VARCHAR(255),
    tool_params JSONB,
    tool_result JSONB,

    -- Metrics
    tokens_input INTEGER,
    tokens_output INTEGER,
    cost_usd NUMERIC(10, 6),
    latency_ms INTEGER,

    -- Status
    status VARCHAR(50),            -- success, error
    error TEXT,

    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_job_steps_job_id ON job_steps(job_id);
CREATE INDEX idx_job_steps_created_at ON job_steps(created_at);

-- ==================================================
-- MEMORY & STATE
-- ==================================================

CREATE TABLE agent_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id VARCHAR(255) NOT NULL REFERENCES agents(id),
    user_id VARCHAR(255),
    session_key VARCHAR(255) NOT NULL,
    session_data JSONB NOT NULL DEFAULT '{}',

    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_accessed_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ,

    UNIQUE(agent_id, user_id, session_key)
);

CREATE INDEX idx_sessions_agent_user ON agent_sessions(agent_id, user_id);
CREATE INDEX idx_sessions_expires_at ON agent_sessions(expires_at);

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE agent_memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id VARCHAR(255) NOT NULL REFERENCES agents(id),
    entity_id VARCHAR(255),        -- customer_id, project_id, etc.
    entity_type VARCHAR(100),      -- customer, project, conversation, etc.

    content TEXT NOT NULL,
    summary TEXT,
    embedding vector(1536),        -- OpenAI ada-002 / text-embedding-3-small

    importance_score FLOAT,        -- 0.0-1.0
    access_count INTEGER DEFAULT 0,
    last_accessed_at TIMESTAMPTZ,

    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_memories_agent_entity ON agent_memories(agent_id, entity_id);
CREATE INDEX idx_memories_embedding ON agent_memories USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
CREATE INDEX idx_memories_importance ON agent_memories(importance_score DESC);

-- ==================================================
-- METRICS & OBSERVABILITY
-- ==================================================

CREATE TABLE agent_metrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    timestamp TIMESTAMPTZ DEFAULT NOW(),

    -- Dimensions
    agent_id VARCHAR(255),
    job_id UUID REFERENCES jobs(id),
    llm_provider VARCHAR(50),
    llm_model VARCHAR(100),
    tool_name VARCHAR(255),

    -- Metric type
    metric_type VARCHAR(100),      -- latency, tokens, cost, error, throughput
    metric_name VARCHAR(255),
    metric_value NUMERIC,
    metric_unit VARCHAR(50),       -- ms, count, usd, percent

    -- Additional dimensions
    dimensions JSONB DEFAULT '{}',
    tags TEXT[]
);

CREATE INDEX idx_metrics_timestamp ON agent_metrics(timestamp DESC);
CREATE INDEX idx_metrics_agent_time ON agent_metrics(agent_id, timestamp DESC);
CREATE INDEX idx_metrics_type ON agent_metrics(metric_type, metric_name);

-- Hypertable for time-series (if using TimescaleDB)
-- SELECT create_hypertable('agent_metrics', 'timestamp', if_not_exists => TRUE);

CREATE TABLE error_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    timestamp TIMESTAMPTZ DEFAULT NOW(),

    agent_id VARCHAR(255),
    job_id UUID REFERENCES jobs(id),

    error_category VARCHAR(100),   -- timeout, validation, security, dependency, resource
    error_severity VARCHAR(50),    -- info, warning, error, critical, fatal
    error_message TEXT NOT NULL,
    error_stack_trace TEXT,
    error_context JSONB DEFAULT '{}',

    correlation_id VARCHAR(255),
    resolved BOOLEAN DEFAULT FALSE,
    resolution_notes TEXT
);

CREATE INDEX idx_errors_timestamp ON error_logs(timestamp DESC);
CREATE INDEX idx_errors_agent ON error_logs(agent_id);
CREATE INDEX idx_errors_severity ON error_logs(error_severity) WHERE resolved = FALSE;

-- ==================================================
-- CONFIGURATION & GOVERNANCE
-- ==================================================

CREATE TABLE agent_limits (
    agent_id VARCHAR(255) PRIMARY KEY REFERENCES agents(id),

    -- Token limits
    max_tokens_per_call INTEGER DEFAULT 4000,
    max_tokens_per_day INTEGER,
    max_tokens_per_month INTEGER,

    -- Cost limits
    max_cost_per_day_usd NUMERIC(10, 2),
    max_cost_per_month_usd NUMERIC(10, 2),

    -- Rate limits
    max_calls_per_minute INTEGER DEFAULT 60,
    max_calls_per_hour INTEGER DEFAULT 1000,

    -- Execution limits
    max_concurrent_jobs INTEGER DEFAULT 5,
    max_runtime_seconds INTEGER DEFAULT 300,

    -- Enforcement
    enforce_limits BOOLEAN DEFAULT TRUE,
    alert_on_80_percent BOOLEAN DEFAULT TRUE,

    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    timestamp TIMESTAMPTZ DEFAULT NOW(),

    event_type VARCHAR(100),       -- agent_created, job_started, config_changed, etc.
    actor VARCHAR(255),            -- user_id, agent_id, system
    action VARCHAR(255),
    resource_type VARCHAR(100),
    resource_id VARCHAR(255),

    changes JSONB,                 -- Before/after for config changes
    metadata JSONB DEFAULT '{}',

    ip_address VARCHAR(45),
    user_agent TEXT
);

CREATE INDEX idx_audit_timestamp ON audit_log(timestamp DESC);
CREATE INDEX idx_audit_actor ON audit_log(actor);
CREATE INDEX idx_audit_resource ON audit_log(resource_type, resource_id);
```

### 2.2 Agent Registry Format (YAML)

```yaml
# agents_registry.yaml

version: "1.0"

defaults:
  llm_provider: "anthropic"
  max_retries: 3
  timeout_seconds: 300

agents:
  product_agent:
    name: "Product Agent H59"
    description: "Generates revenue offers and pricing recommendations"
    class: "aican.agents.product_agent_h59.ProductAgentH59"
    enabled: true

    llm:
      provider: "anthropic"
      model: "claude-3-opus-20240229"
      fallback_model: "claude-3-sonnet-20240229"
      temperature: 0.7
      max_tokens: 4000

    tools:
      - gmail
      - notion
      - google_sheets
      - vertex_pricing_calculator

    triggers:
      - type: cron
        schedule: "0 6 * * *"  # Daily at 6 AM
        enabled: true
        description: "Daily product summary"

      - type: bus_event
        pattern: "product:offer_request"
        enabled: true

      - type: webhook
        path: "/webhooks/product-agent"
        enabled: true

    limits:
      max_tokens_per_day: 50000
      max_cost_per_day_usd: 10.00
      max_concurrent_jobs: 3
      max_steps: 10
      timeout_seconds: 300

    guardrails:
      validate_input: true
      validate_output: true
      mask_pii: true
      require_approval_for:
        - high_value_offers  # > $10k
        - customer_communication

    retry_policy:
      max_retries: 3
      backoff_multiplier: 2
      max_backoff_seconds: 60

    metadata:
      owner: "team@aican.ai"
      version: "1.2.0"
      slo_latency_p95: 5000  # ms

  gmail_agent:
    name: "Gmail Product Agent"
    description: "Processes emails, classifies, learns style"
    class: "aican.agents.gmail_product_agent.GmailProductAgent"
    enabled: true

    llm:
      provider: "anthropic"
      model: "claude-3-sonnet-20240229"
      temperature: 0.5
      max_tokens: 2000

    tools:
      - gmail
      - calendar
      - notion

    triggers:
      - type: cron
        schedule: "*/10 * * * *"  # Every 10 minutes
        enabled: true

    limits:
      max_tokens_per_day: 30000
      max_cost_per_day_usd: 5.00
      max_concurrent_jobs: 2
      timeout_seconds: 120

    guardrails:
      validate_input: true
      mask_pii: true

    metadata:
      owner: "team@aican.ai"
      version: "1.0.0"

  deployment_agent:
    name: "Deployment Agent"
    description: "Manages Vercel/n8n/Docker/Kubernetes deployments"
    class: "aican.agents.deployment_agent.DeploymentAgent"
    enabled: true

    llm:
      provider: "openai"
      model: "gpt-4o"
      temperature: 0.3
      max_tokens: 3000

    tools:
      - vercel
      - n8n
      - docker
      - kubernetes
      - github

    triggers:
      - type: bus_event
        pattern: "deployment:request"
        enabled: true

      - type: webhook
        path: "/webhooks/deploy"
        enabled: true

    limits:
      max_concurrent_jobs: 1  # One deployment at a time
      timeout_seconds: 600    # 10 minutes

    guardrails:
      require_approval_for:
        - production_deployment

    metadata:
      owner: "devops@aican.ai"
      version: "2.1.0"
      critical: true
```

---

## 3. CORE COMPONENTS IMPLEMENTATION

### 3.1 Unified LLM Client

```python
# aican/runtime/llm_client.py

from typing import Any, Dict, List, Literal, Optional
from dataclasses import dataclass
import time
import asyncio
from anthropic import AsyncAnthropic
from openai import AsyncOpenAI
import google.generativeai as genai

from aican.monitoring.metrics_collector import MetricsCollector
from aican.security.secrets import get_secret

@dataclass
class LLMUsage:
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost_usd: float

@dataclass
class LLMResponse:
    content: str
    tool_calls: List[Dict[str, Any]]
    usage: LLMUsage
    model: str
    provider: str
    finish_reason: str
    metadata: Dict[str, Any]

class LLMClient:
    """Unified client for Claude, OpenAI, Gemini with observability"""

    COSTS = {
        # Anthropic (per 1M tokens)
        "claude-3-opus-20240229": {"input": 15.00, "output": 75.00},
        "claude-3-sonnet-20240229": {"input": 3.00, "output": 15.00},
        "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},

        # OpenAI (per 1M tokens)
        "gpt-4o": {"input": 2.50, "output": 10.00},
        "gpt-4o-mini": {"input": 0.15, "output": 0.60},
        "gpt-4-turbo": {"input": 10.00, "output": 30.00},

        # Google (per 1M tokens)
        "gemini-1.5-pro": {"input": 1.25, "output": 5.00},
        "gemini-1.5-flash": {"input": 0.075, "output": 0.30},
    }

    def __init__(
        self,
        provider: Literal["anthropic", "openai", "google"],
        model: str,
        api_key: Optional[str] = None,
        metrics_collector: Optional[MetricsCollector] = None
    ):
        self.provider = provider
        self.model = model
        self.metrics = metrics_collector or MetricsCollector()

        # Initialize provider client
        if provider == "anthropic":
            self.client = AsyncAnthropic(api_key=api_key or get_secret("ANTHROPIC_API_KEY"))
        elif provider == "openai":
            self.client = AsyncOpenAI(api_key=api_key or get_secret("OPENAI_API_KEY"))
        elif provider == "google":
            genai.configure(api_key=api_key or get_secret("GOOGLE_API_KEY"))
            self.client = genai.GenerativeModel(model)
        else:
            raise ValueError(f"Unsupported provider: {provider}")

    async def complete(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]] = None,
        max_tokens: int = 1024,
        temperature: float = 0.7,
        metadata: Optional[Dict[str, Any]] = None
    ) -> LLMResponse:
        """Unified completion method with automatic retries & metrics"""

        start_time = time.time()
        metadata = metadata or {}

        try:
            # Provider-specific call
            if self.provider == "anthropic":
                response = await self._call_anthropic(messages, tools, max_tokens, temperature)
            elif self.provider == "openai":
                response = await self._call_openai(messages, tools, max_tokens, temperature)
            elif self.provider == "google":
                response = await self._call_google(messages, tools, max_tokens, temperature)

            # Calculate metrics
            latency_ms = (time.time() - start_time) * 1000
            cost_usd = self._calculate_cost(response.usage)

            # Record metrics
            await self.metrics.record_llm_call(
                provider=self.provider,
                model=self.model,
                tokens_input=response.usage.input_tokens,
                tokens_output=response.usage.output_tokens,
                latency_ms=latency_ms,
                cost_usd=cost_usd,
                success=True,
                metadata=metadata
            )

            return response

        except Exception as e:
            latency_ms = (time.time() - start_time) * 1000

            # Record error
            await self.metrics.record_llm_error(
                provider=self.provider,
                model=self.model,
                error=str(e),
                latency_ms=latency_ms,
                metadata=metadata
            )

            raise

    async def _call_anthropic(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]],
        max_tokens: int,
        temperature: float
    ) -> LLMResponse:
        """Call Anthropic Claude API"""

        # Prepare request
        request_params = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        if tools:
            request_params["tools"] = tools

        # Call API
        response = await self.client.messages.create(**request_params)

        # Parse response
        content = ""
        tool_calls = []

        for block in response.content:
            if block.type == "text":
                content += block.text
            elif block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "input": block.input
                })

        usage = LLMUsage(
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            total_tokens=response.usage.input_tokens + response.usage.output_tokens,
            cost_usd=self._calculate_cost_for_usage(
                response.usage.input_tokens,
                response.usage.output_tokens
            )
        )

        return LLMResponse(
            content=content,
            tool_calls=tool_calls,
            usage=usage,
            model=self.model,
            provider="anthropic",
            finish_reason=response.stop_reason,
            metadata={"response_id": response.id}
        )

    async def _call_openai(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]],
        max_tokens: int,
        temperature: float
    ) -> LLMResponse:
        """Call OpenAI API"""

        request_params = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        if tools:
            request_params["tools"] = tools

        response = await self.client.chat.completions.create(**request_params)

        message = response.choices[0].message
        content = message.content or ""
        tool_calls = []

        if message.tool_calls:
            tool_calls = [
                {
                    "id": tc.id,
                    "name": tc.function.name,
                    "input": json.loads(tc.function.arguments)
                }
                for tc in message.tool_calls
            ]

        usage = LLMUsage(
            input_tokens=response.usage.prompt_tokens,
            output_tokens=response.usage.completion_tokens,
            total_tokens=response.usage.total_tokens,
            cost_usd=self._calculate_cost_for_usage(
                response.usage.prompt_tokens,
                response.usage.completion_tokens
            )
        )

        return LLMResponse(
            content=content,
            tool_calls=tool_calls,
            usage=usage,
            model=self.model,
            provider="openai",
            finish_reason=response.choices[0].finish_reason,
            metadata={"response_id": response.id}
        )

    async def _call_google(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict[str, Any]]],
        max_tokens: int,
        temperature: float
    ) -> LLMResponse:
        """Call Google Gemini API"""

        # Convert messages to Gemini format
        gemini_messages = self._convert_to_gemini_format(messages)

        # Generate content
        response = await self.client.generate_content_async(
            gemini_messages,
            generation_config={
                "temperature": temperature,
                "max_output_tokens": max_tokens,
            },
            tools=tools if tools else None
        )

        content = response.text
        tool_calls = []

        # Parse function calls (if any)
        for part in response.candidates[0].content.parts:
            if hasattr(part, "function_call"):
                tool_calls.append({
                    "name": part.function_call.name,
                    "input": dict(part.function_call.args)
                })

        # Estimate token usage (Gemini doesn't always provide exact counts)
        input_tokens = response.usage_metadata.prompt_token_count
        output_tokens = response.usage_metadata.candidates_token_count

        usage = LLMUsage(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            cost_usd=self._calculate_cost_for_usage(input_tokens, output_tokens)
        )

        return LLMResponse(
            content=content,
            tool_calls=tool_calls,
            usage=usage,
            model=self.model,
            provider="google",
            finish_reason=response.candidates[0].finish_reason.name,
            metadata={}
        )

    def _calculate_cost_for_usage(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost in USD"""
        if self.model not in self.COSTS:
            return 0.0

        costs = self.COSTS[self.model]
        input_cost = (input_tokens / 1_000_000) * costs["input"]
        output_cost = (output_tokens / 1_000_000) * costs["output"]

        return input_cost + output_cost

    def _calculate_cost(self, usage: LLMUsage) -> float:
        """Calculate cost from usage object"""
        return usage.cost_usd

    def _convert_to_gemini_format(self, messages: List[Dict[str, str]]) -> List:
        """Convert OpenAI-style messages to Gemini format"""
        # Implementation details...
        pass
```

### 3.2 Agent Registry

```python
# aican/runtime/agent_registry.py

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import yaml
from pathlib import Path
import importlib

@dataclass
class AgentTrigger:
    type: str  # cron, webhook, bus_event, manual
    enabled: bool = True
    schedule: Optional[str] = None  # For cron
    event_pattern: Optional[str] = None  # For bus_event
    webhook_path: Optional[str] = None  # For webhook
    description: Optional[str] = None

@dataclass
class AgentLLMConfig:
    provider: str  # anthropic, openai, google
    model: str
    fallback_model: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 2048

@dataclass
class AgentLimits:
    max_tokens_per_day: Optional[int] = None
    max_cost_per_day_usd: Optional[float] = None
    max_concurrent_jobs: int = 5
    max_steps: int = 10
    timeout_seconds: int = 300

@dataclass
class AgentGuardrails:
    validate_input: bool = True
    validate_output: bool = True
    mask_pii: bool = False
    require_approval_for: List[str] = field(default_factory=list)

@dataclass
class AgentRetryPolicy:
    max_retries: int = 3
    backoff_multiplier: int = 2
    max_backoff_seconds: int = 60

@dataclass
class AgentConfig:
    id: str
    name: str
    description: str
    class_path: str  # Python import path
    enabled: bool
    llm: AgentLLMConfig
    tools: List[str]
    triggers: List[AgentTrigger]
    limits: AgentLimits
    guardrails: AgentGuardrails
    retry_policy: AgentRetryPolicy
    metadata: Dict[str, Any] = field(default_factory=dict)

class AgentRegistry:
    """Central registry for agent configurations"""

    def __init__(self, config_path: str = "agents_registry.yaml"):
        self.config_path = Path(config_path)
        self.agents: Dict[str, AgentConfig] = {}
        self._load_registry()

    def _load_registry(self):
        """Load agent registry from YAML"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Agent registry not found: {self.config_path}")

        with open(self.config_path, "r") as f:
            data = yaml.safe_load(f)

        defaults = data.get("defaults", {})

        for agent_id, agent_data in data.get("agents", {}).items():
            # Apply defaults
            agent_data = {**defaults, **agent_data}

            # Parse triggers
            triggers = [
                AgentTrigger(
                    type=t["type"],
                    enabled=t.get("enabled", True),
                    schedule=t.get("schedule"),
                    event_pattern=t.get("pattern"),
                    webhook_path=t.get("path"),
                    description=t.get("description")
                )
                for t in agent_data.get("triggers", [])
            ]

            # Parse LLM config
            llm_config = AgentLLMConfig(
                provider=agent_data["llm"]["provider"],
                model=agent_data["llm"]["model"],
                fallback_model=agent_data["llm"].get("fallback_model"),
                temperature=agent_data["llm"].get("temperature", 0.7),
                max_tokens=agent_data["llm"].get("max_tokens", 2048)
            )

            # Parse limits
            limits_data = agent_data.get("limits", {})
            limits = AgentLimits(
                max_tokens_per_day=limits_data.get("max_tokens_per_day"),
                max_cost_per_day_usd=limits_data.get("max_cost_per_day_usd"),
                max_concurrent_jobs=limits_data.get("max_concurrent_jobs", 5),
                max_steps=limits_data.get("max_steps", 10),
                timeout_seconds=limits_data.get("timeout_seconds", 300)
            )

            # Parse guardrails
            guardrails_data = agent_data.get("guardrails", {})
            guardrails = AgentGuardrails(
                validate_input=guardrails_data.get("validate_input", True),
                validate_output=guardrails_data.get("validate_output", True),
                mask_pii=guardrails_data.get("mask_pii", False),
                require_approval_for=guardrails_data.get("require_approval_for", [])
            )

            # Parse retry policy
            retry_data = agent_data.get("retry_policy", {})
            retry_policy = AgentRetryPolicy(
                max_retries=retry_data.get("max_retries", 3),
                backoff_multiplier=retry_data.get("backoff_multiplier", 2),
                max_backoff_seconds=retry_data.get("max_backoff_seconds", 60)
            )

            # Create agent config
            config = AgentConfig(
                id=agent_id,
                name=agent_data["name"],
                description=agent_data["description"],
                class_path=agent_data["class"],
                enabled=agent_data.get("enabled", True),
                llm=llm_config,
                tools=agent_data.get("tools", []),
                triggers=triggers,
                limits=limits,
                guardrails=guardrails,
                retry_policy=retry_policy,
                metadata=agent_data.get("metadata", {})
            )

            self.agents[agent_id] = config

    def get_agent(self, agent_id: str) -> Optional[AgentConfig]:
        """Get agent configuration by ID"""
        return self.agents.get(agent_id)

    def list_agents(self, enabled_only: bool = True) -> List[AgentConfig]:
        """List all agents"""
        agents = list(self.agents.values())
        if enabled_only:
            agents = [a for a in agents if a.enabled]
        return agents

    def list_agents_with_trigger(self, trigger_type: str) -> List[AgentConfig]:
        """List agents with specific trigger type"""
        result = []
        for agent in self.agents.values():
            if agent.enabled:
                for trigger in agent.triggers:
                    if trigger.type == trigger_type and trigger.enabled:
                        result.append(agent)
                        break
        return result

    def instantiate_agent(self, agent_id: str) -> Any:
        """Dynamically instantiate agent class"""
        config = self.get_agent(agent_id)
        if not config:
            raise ValueError(f"Agent not found: {agent_id}")

        # Import class
        module_path, class_name = config.class_path.rsplit(".", 1)
        module = importlib.import_module(module_path)
        agent_class = getattr(module, class_name)

        # Instantiate (assuming default constructor)
        return agent_class()
```

### 3.3 Job Queue

```python
# aican/runtime/job_queue.py

from typing import Optional, Dict, Any, List
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import json
import redis
from rq import Queue, Retry
from rq.job import Job as RQJob
import uuid

@dataclass
class Job:
    id: str
    agent_id: str
    trigger_id: Optional[str]
    priority: int  # 0=P0, 1=P1, 2=P2, 3=P3
    input_messages: List[Dict[str, str]]
    input_context: Dict[str, Any]
    max_tokens: int
    max_steps: int
    timeout_seconds: int
    max_retries: int
    correlation_id: Optional[str] = None
    idempotency_key: Optional[str] = None
    metadata: Dict[str, Any] = None
    created_at: Optional[datetime] = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()
        if self.metadata is None:
            self.metadata = {}

class JobQueue:
    """Redis-based job queue with priority support"""

    PRIORITY_QUEUES = {
        0: "p0_critical",
        1: "p1_high",
        2: "p2_normal",
        3: "p3_low"
    }

    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_conn = redis.from_url(redis_url)
        self.queues = {
            priority: Queue(queue_name, connection=self.redis_conn)
            for priority, queue_name in self.PRIORITY_QUEUES.items()
        }

    def enqueue(self, job: Job) -> str:
        """Enqueue job with priority"""

        # Check idempotency
        if job.idempotency_key:
            existing = self.redis_conn.get(f"idem:{job.idempotency_key}")
            if existing:
                return existing.decode("utf-8")

        # Get priority queue
        queue = self.queues.get(job.priority, self.queues[2])

        # Enqueue with retry policy
        rq_job = queue.enqueue(
            "aican.runtime.agent_worker.execute_job",
            job_id=job.id,
            job_data=asdict(job),
            retry=Retry(max=job.max_retries),
            job_timeout=job.timeout_seconds,
            result_ttl=86400,  # Keep results for 24 hours
            job_id=job.id  # Use our UUID
        )

        # Store idempotency key
        if job.idempotency_key:
            self.redis_conn.setex(
                f"idem:{job.idempotency_key}",
                timedelta(hours=24),
                job.id
            )

        return job.id

    def create_and_enqueue(
        self,
        agent_id: str,
        input_messages: List[Dict[str, str]],
        priority: int = 2,
        input_context: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        **kwargs
    ) -> str:
        """Create and enqueue job in one step"""

        job = Job(
            id=str(uuid.uuid4()),
            agent_id=agent_id,
            trigger_id=kwargs.get("trigger_id"),
            priority=priority,
            input_messages=input_messages,
            input_context=input_context or {},
            max_tokens=kwargs.get("max_tokens", 2048),
            max_steps=kwargs.get("max_steps", 10),
            timeout_seconds=kwargs.get("timeout_seconds", 300),
            max_retries=kwargs.get("max_retries", 3),
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
            metadata=kwargs.get("metadata", {})
        )

        return self.enqueue(job)

    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job status"""
        rq_job = RQJob.fetch(job_id, connection=self.redis_conn)
        if not rq_job:
            return None

        return {
            "id": rq_job.id,
            "status": rq_job.get_status(),
            "result": rq_job.result,
            "exc_info": rq_job.exc_info,
            "enqueued_at": rq_job.enqueued_at,
            "started_at": rq_job.started_at,
            "ended_at": rq_job.ended_at
        }

    def cancel_job(self, job_id: str) -> bool:
        """Cancel pending job"""
        try:
            rq_job = RQJob.fetch(job_id, connection=self.redis_conn)
            rq_job.cancel()
            return True
        except:
            return False
```

### 3.4 Agent Worker

```python
# aican/runtime/agent_worker.py

import asyncio
import signal
import sys
from typing import Dict, Any
from datetime import datetime
import structlog

from aican.orchestrator.core import create_orchestrator, AiCanOrchestrator
from aican.runtime.agent_registry import AgentRegistry
from aican.runtime.job_queue import JobQueue
from aican.runtime.llm_client import LLMClient
from aican.security.guardrails import Guardrails
from aican.persistence.state_manager import StateManager
from aican.monitoring.metrics_collector import MetricsCollector

logger = structlog.get_logger()

class AgentWorker:
    """Long-running worker that processes agent jobs from queue"""

    def __init__(
        self,
        orchestrator: AiCanOrchestrator,
        registry: AgentRegistry,
        queue: JobQueue,
        state_manager: StateManager,
        metrics: MetricsCollector,
        guardrails: Guardrails
    ):
        self.orchestrator = orchestrator
        self.registry = registry
        self.queue = queue
        self.state = state_manager
        self.metrics = metrics
        self.guardrails = guardrails
        self.running = False

    async def start(self):
        """Start worker loop"""
        self.running = True
        logger.info("agent_worker_starting")

        # Setup signal handlers
        signal.signal(signal.SIGINT, self._handle_shutdown)
        signal.signal(signal.SIGTERM, self._handle_shutdown)

        # Main loop
        while self.running:
            try:
                # Poll all priority queues (P0 first)
                for priority in sorted(self.queue.PRIORITY_QUEUES.keys()):
                    await self._process_queue(priority)

                # Brief sleep to prevent busy loop
                await asyncio.sleep(1)

            except Exception as e:
                logger.error("agent_worker_error", error=str(e), exc_info=True)
                await asyncio.sleep(5)

        logger.info("agent_worker_stopped")

    async def _process_queue(self, priority: int):
        """Process jobs from specific priority queue"""
        # Implementation uses RQ worker in background
        # This is a simplified version
        pass

    def _handle_shutdown(self, signum, frame):
        """Graceful shutdown"""
        logger.info("agent_worker_shutdown_signal_received", signal=signum)
        self.running = False

# Worker function called by RQ
async def execute_job(job_id: str, job_data: Dict[str, Any]) -> Dict[str, Any]:
    """Execute agent job (called by RQ worker)"""

    logger.info("job_starting", job_id=job_id, agent_id=job_data["agent_id"])

    # Initialize components
    registry = AgentRegistry()
    metrics = MetricsCollector()
    guardrails = Guardrails()
    orchestrator = create_orchestrator()

    # Get agent config
    agent_config = registry.get_agent(job_data["agent_id"])
    if not agent_config:
        raise ValueError(f"Agent not found: {job_data['agent_id']}")

    # Instantiate agent
    agent = registry.instantiate_agent(job_data["agent_id"])

    # Apply input guardrails
    if agent_config.guardrails.validate_input:
        for msg in job_data["input_messages"]:
            validation = await guardrails.validate_input(msg.get("content", ""))
            if not validation.passed:
                raise ValueError(f"Input validation failed: {validation.reason}")

    # Execute agent via orchestrator
    start_time = datetime.utcnow()

    result = await agent.execute(
        messages=job_data["input_messages"],
        context=job_data["input_context"]
    )

    # Apply output guardrails
    if agent_config.guardrails.validate_output:
        validation = await guardrails.validate_output(result.content)
        if not validation.passed:
            raise ValueError(f"Output validation failed: {validation.reason}")

    # Record metrics
    duration = (datetime.utcnow() - start_time).total_seconds()
    await metrics.record_job_completion(
        job_id=job_id,
        agent_id=job_data["agent_id"],
        duration_seconds=duration,
        success=True,
        tokens_used=result.usage.total_tokens if hasattr(result, "usage") else 0
    )

    logger.info("job_completed", job_id=job_id, duration_seconds=duration)

    return {
        "job_id": job_id,
        "status": "completed",
        "result": result,
        "duration_seconds": duration
    }
```

---

## 4. DEPLOYMENT ARCHITECTURE

### 4.1 Docker Compose Stack

```yaml
# docker-compose.yml

version: '3.8'

services:
  postgres:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_DB: aican
      POSTGRES_USER: aican
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./sql/schema.sql:/docker-entrypoint-initdb.d/01_schema.sql
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U aican"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  agent-worker:
    build:
      context: .
      dockerfile: Dockerfile
    command: python -m aican.runtime.worker
    environment:
      POSTGRES_URL: postgresql://aican:${POSTGRES_PASSWORD}@postgres:5432/aican
      REDIS_URL: redis://redis:6379
      ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY}
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      GOOGLE_API_KEY: ${GOOGLE_API_KEY}
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    volumes:
      - ./agents_registry.yaml:/app/agents_registry.yaml:ro
    deploy:
      replicas: 2  # Run 2 workers
      resources:
        limits:
          cpus: '2'
          memory: 2G

  scheduler:
    build:
      context: .
      dockerfile: Dockerfile
    command: python -m aican.runtime.scheduler
    environment:
      POSTGRES_URL: postgresql://aican:${POSTGRES_PASSWORD}@postgres:5432/aican
      REDIS_URL: redis://redis:6379
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    volumes:
      - ./agents_registry.yaml:/app/agents_registry.yaml:ro

  prometheus:
    image: prom/prometheus:latest
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - prometheus_data:/prometheus
    ports:
      - "9090:9090"
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'

  grafana:
    image: grafana/grafana:latest
    environment:
      GF_SECURITY_ADMIN_PASSWORD: ${GRAFANA_PASSWORD}
    volumes:
      - grafana_data:/var/lib/grafana
      - ./monitoring/dashboards:/etc/grafana/provisioning/dashboards:ro
      - ./monitoring/datasources:/etc/grafana/provisioning/datasources:ro
    ports:
      - "3000:3000"
    depends_on:
      - prometheus

  jaeger:
    image: jaegertracing/all-in-one:latest
    environment:
      COLLECTOR_ZIPKIN_HOST_PORT: :9411
    ports:
      - "5775:5775/udp"
      - "6831:6831/udp"
      - "6832:6832/udp"
      - "5778:5778"
      - "16686:16686"
      - "14268:14268"
      - "14250:14250"
      - "9411:9411"

volumes:
  postgres_data:
  redis_data:
  prometheus_data:
  grafana_data:
```

---

## 5. ZERO REGRESSION VALIDATION

### 5.1 Test Suite

```python
# tests/test_backward_compatibility.py

import pytest
from aican.agents.product_agent_h59 import ProductAgentH59
from aican.orchestrator.core import create_orchestrator
from aican.runtime.agent_worker import execute_job
from aican.runtime.job_queue import JobQueue

class TestBackwardCompatibility:
    """Ensure existing agents work unchanged"""

    def test_existing_agent_direct_call(self):
        """Test direct agent instantiation (old way)"""
        agent = ProductAgentH59()
        result = agent.execute(messages=[{"role": "user", "content": "Test"}])
        assert result is not None

    def test_orchestrator_unchanged(self):
        """Test existing orchestrator still works"""
        orchestrator = create_orchestrator()
        assert orchestrator is not None
        assert hasattr(orchestrator, "execute")

    @pytest.mark.asyncio
    async def test_agent_via_new_runtime(self):
        """Test agent works through new runtime"""
        queue = JobQueue()
        job_id = queue.create_and_enqueue(
            agent_id="product_agent",
            input_messages=[{"role": "user", "content": "Test"}],
            priority=2
        )
        assert job_id is not None

    def test_jsonl_bus_still_works(self):
        """Test JSONL bus backward compatibility"""
        from aican.orchestrator.bus_client import BusClientV3
        client = BusClientV3()
        # Post message
        msg = client.post_message(...)
        # Verify it's in JSONL
        assert msg_in_jsonl_file(msg)
```

### 5.2 Performance Regression Tests

```python
# tests/test_performance_regression.py

import pytest
import time
from aican.agents.product_agent_h59 import ProductAgentH59

class TestPerformanceRegression:
    """Ensure no latency regression"""

    BASELINE_LATENCY_P95 = 450  # ms (from existing system)
    ALLOWED_VARIANCE = 0.10  # 10%

    @pytest.mark.asyncio
    async def test_agent_latency_no_regression(self):
        """Test agent latency hasn't increased"""
        agent = ProductAgentH59()

        # Run 100 iterations
        latencies = []
        for _ in range(100):
            start = time.time()
            await agent.execute(messages=[{"role": "user", "content": "Test"}])
            latency = (time.time() - start) * 1000  # Convert to ms
            latencies.append(latency)

        # Calculate p95
        latencies.sort()
        p95 = latencies[int(len(latencies) * 0.95)]

        # Assert no regression
        max_allowed = self.BASELINE_LATENCY_P95 * (1 + self.ALLOWED_VARIANCE)
        assert p95 <= max_allowed, f"Latency regression detected: {p95}ms > {max_allowed}ms"
```

---

## 6. IMPLEMENTATION TIMELINE

### Week 1: Core Infrastructure
**Days 1-2**: Unified LLM Client + Secrets
- Implement `LLMClient` with Claude/OpenAI/Gemini
- Setup secrets management
- Unit tests

**Days 3-4**: Agent Registry + Job Queue
- Implement `AgentRegistry` (YAML loading)
- Implement `JobQueue` (Redis)
- Create `agents_registry.yaml`
- Unit tests

**Days 5-7**: Agent Worker Runtime
- Implement `AgentWorker`
- Integration with existing orchestrator
- End-to-end testing

### Week 2: Security & Validation
**Days 8-9**: Guardrails
- Implement input/output validation
- PII masking
- Unit tests

**Days 10-11**: Integration Testing
- Full workflow tests
- Backward compatibility validation
- Performance regression tests

**Days 12-14**: Documentation & Deployment
- Docker Compose stack
- Deployment scripts
- Operational runbook

### Week 3: Persistence & Observability
**Days 15-17**: PostgreSQL Migration
- Schema creation
- Migration scripts (SQLite → PostgreSQL)
- pgvector setup
- Data validation

**Days 18-21**: Observability Stack
- Prometheus metrics
- Grafana dashboards
- Jaeger tracing
- Alert rules

### Week 4: Production Readiness
**Days 22-24**: Load Testing
- Simulate production load
- Identify bottlenecks
- Performance tuning

**Days 25-27**: Validation & Documentation
- Statistical validation (H0M framework)
- Final backward compatibility check
- Production deployment guide

**Day 28**: Production Deployment
- Deploy to production
- Monitor metrics
- Gradual rollout

---

## 7. SUCCESS CRITERIA

### Functional Requirements
✅ All 40+ existing agents work unchanged
✅ JSONL bus continues to function
✅ At least 1 agent runs autonomously on schedule
✅ Job queue handles 1000+ jobs/day
✅ Retry logic works correctly
✅ Guardrails prevent invalid inputs/outputs
✅ Cost tracking accurate to within 1%

### Performance Requirements
✅ Latency p95 ≤ 110% of baseline
✅ Throughput ≥ 90% of baseline
✅ Error rate < 2%
✅ Worker startup time < 10s
✅ Job dequeue latency < 100ms

### Operational Requirements
✅ Zero data loss during migration
✅ Rollback capability at each phase
✅ Comprehensive test coverage (>80%)
✅ Dashboards show real-time metrics
✅ Alerts fire correctly
✅ Documentation complete

### Scientific Validation
✅ H0M test passes (p < 0.05)
✅ NNP scores validated
✅ Statistical significance confirmed
✅ 7-day production validation successful

---

**Document Status**: ✅ Ready for Implementation
**Approval Required**: Yes (Tu Agent)
**Next Step**: Phase 4 Implementation
