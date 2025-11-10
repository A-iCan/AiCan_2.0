# Provider Routing & Cost Governance Layer

**Purpose:** Centralized model routing, cost tracking, and budget enforcement for all AI agents.

**Architecture:** API-first routing with explicit per-provider budgets and telemetry.

## Provider Configuration

Each provider requires:
- API keys (BYOK - Bring Your Own Key)
- Rate limits per service
- Budget alerts
- Usage telemetry (tokens, cost estimate, latency)

## Supported Providers

### Anthropic (Claude API)
- **Endpoint:** Anthropic Console / API
- **Authentication:** `ANTHROPIC_API_KEY` (BYOK)
- **Billing:** Per-token pricing (explicit in Console)
- **Rate Limits:** Configurable per model/service
- **Budget Alerts:** Set in Anthropic Console

### Google (Gemini API)
- **Endpoint:** AI Studio (simple) or Vertex AI (GCP)
- **Authentication:** `GOOGLE_API_KEY` (AI Studio) or ADC (Vertex)
- **Billing:** Per-token pricing (separate from consumer Google One plans)
- **Rate Limits:** Configurable per model/service
- **Budget Alerts:** Set in AI Studio or GCP billing

### Important Distinctions

**DO NOT CONFUSE:**
- **Consumer plans** (Google One AI Advanced/Ultra, Cursor Pro) → High limits for IDE assistants, NOT API usage
- **API/Developer billing** (Anthropic Console, AI Studio, Vertex) → Per-token metering, explicit pricing

**IDE Assistants (Ergonomics Only):**
- Claude Code (VS Code/JetBrains/CLI)
- Gemini Code Assist
- Cursor Pro
- **Purpose:** Developer productivity, NOT cost elimination
- **Do NOT route programmatic agents through IDE assistants**

## Routing Layer Design

All programmatic agents/services MUST:
1. Use explicit API keys (BYOK)
2. Route through provider APIs (Console/AI Studio/Vertex)
3. Log usage (tokens, cost, latency)
4. Respect rate limits and budgets
5. Fail gracefully on budget exhaustion

## Cost Governance

- **Per-service budgets:** Set in provider consoles
- **Usage telemetry:** Log all API calls with metadata
- **Budget alerts:** Configure in provider dashboards
- **Cost forensics:** Post-hoc analysis via telemetry logs

---

**Last Updated:** 2025-11-10T09:30:00Z  
**Status:** Factory-Floor v2 - Corrected cost governance model

