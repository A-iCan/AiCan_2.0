# Jules Agent Guidelines for AiCan_2.0

## Mission
Maximize Jules utilization: **300 tasks per day** for rapid automation and monetization.

## Naming Conventions
- Agents: `*_agent.py` with CamelCase classes
- Tests: `test_*.py` with pytest fixtures
- Configs: `*.toml` or `config/*.json`
- Workflows: `.github/workflows/*.yml`

## Preferred Patterns
- Async/await for all I/O operations
- Pydantic v2 for data validation (BaseModel, Field)
- Structured logging with correlation IDs
- Type hints on all function signatures
- F²S² principles: Fast, Safe, Simple, Scalable

## Anti-Patterns
- ❌ Hardcoded paths (use Path objects from pathlib)
- ❌ Secrets in code (use environment variables)
- ❌ Blocking I/O in async contexts
- ❌ Duplicate agent functionality (consolidate following Google ADK)

## Test Requirements
- 60%+ coverage for production code (target: 75%)
- Integration tests for agent workflows
- Mock external API calls with respx/httpx
- pytest-asyncio for async tests

## Agent Consolidation Target
- Current: 71 agents
- Target: 15-20 agents (Google ADK microservices pattern)
- Consolidate into: Customer, Development, Deployment, Analytics, Communication agents

## Priority Tasks for Jules
1. Dependency updates (pip-audit, security patches)
2. Test generation (improve coverage from 60% → 75%)
3. Code refactoring (type hints, docstrings)
4. Documentation updates (README, API docs)
5. Bug fixes (<200 lines of code)
