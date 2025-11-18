# Show HN: AiCan Studio – Multi-Agent Orchestration for Creators

**Link:** [AiCan Studio Beta](https://theanhbach.gumroad.com/l/gfioii)

I've been building **AiCan Studio** – a production-ready multi-agent orchestration system designed for creators and developers who want to automate complex workflows without managing infrastructure.

## What it does

- **Multi-agent workflows** with retries, timeouts, and graceful recovery
- **Production contracts** with schema validation and observability
- **Provider abstraction** with deterministic record/replay and budget enforcement
- **Creator-focused** workspace tuned for solo creators and small studios

## Why I built it

After years of building agent systems, I kept hitting the same problems:
- Workflows failing silently
- No way to resume from checkpoints
- Hard to test agent interactions
- Expensive API calls with no budget controls

AiCan Studio solves these with enterprise-grade infrastructure that "just works" out of the box.

## What's included (Creator Tier - $19/mo)

- Multi-agent orchestration engine
- Workflow engine with checkpoints
- Provider abstraction (OpenAI, Anthropic, etc.)
- Structured logging and observability
- Budget enforcement and cost tracking
- Health monitoring and capability discovery

## Technical highlights

- **Reliable execution**: Retries, timeouts, checkpoints for resilience
- **Graceful recovery**: Resume workflows from any checkpoint
- **Signal handling**: Graceful shutdown on SIGTERM/SIGINT
- **Record/Replay**: Deterministic testing with request cassettes
- **Budget enforcement**: Hard limits prevent runaway costs
- **Cost transparency**: Per-request cost tracking and reporting

## Current status

**Closed paid beta** via Gumroad. Currently onboarding creators and small studios.

I'd love feedback from the HN community:
- What workflows would you automate?
- What features are missing?
- Pricing feedback?

**Try it:** [AiCan Studio Beta - $19/mo](https://theanhbach.gumroad.com/l/gfioii)

---

*Built with Python, following production best practices. Open source core, with managed infrastructure for creators.*

