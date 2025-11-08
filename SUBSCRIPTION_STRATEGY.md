# Subscription Optimization Strategy (P0)

## Roles by strength

- Claude Max (Sonnet/Opus): Code, refactor, deep reasoning
- Google Gemini (2.0/2.5 family): Multimodal + long-context synthesis
- ChatGPT Team: Research synthesis + fallback

## Routing (capability/complexity/availability)

- Simple/fast: Claude Haiku or Gemini Flash
- Medium reasoning: Claude Sonnet or Gemini Pro
- Complex/novel: Claude Opus; multimodal-heavy: Gemini
- Overflow/failover: Prefer Gemini when others near limits

## Parallel execution

- Run providers in parallel; merge results deterministically.
- Measure wall-clock speedup; target ≥2.5× on mixed workloads.

## Capacity & safety

- Track per-provider usage; stop at 90% of soft limits.
- Enforce guardrails: input/output filters, PII masking, grounding, audit.
- Sandbox any generated code: no network by default.

## ROI tracking (weekly)

- Utilization ↑ to 80–90%; cost per task ↓ ≥40%; P95 latency ≤ prior.
