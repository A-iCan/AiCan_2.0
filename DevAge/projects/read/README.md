# Read Project - DevAge Orchestration

**Project:** Read (AI-powered storybook generator)
**Status:** First-class AiCan 2.0 project
**Canonical Spec:** `../../docs/READ_PROJECT_SPECIFICATION.md`
**Application Code:** `../../apps/read/`

---

## Purpose

This directory contains DevAge orchestration configs for the Read project:
- Agent definitions specific to Read workflows
- Experiment tracking (H-experiments for Read improvements)
- Flow documentation (how Read agents coordinate via Bus v3)

---

## Structure

```
DevAge/projects/read/
├── README.md              # This file
├── agents.yaml            # Read-specific agent configurations
├── flows.md               # Agent coordination flows (Bus v3)
└── experiments/           # H-experiments for Read optimization
    └── (future H-experiments)
```

---

## Relationship to Other Components

| Component | Location | Relationship |
|-----------|----------|--------------|
| **Product Spec** | `docs/READ_PROJECT_SPECIFICATION.md` | Authority for Read requirements |
| **Application** | `apps/read/` | Frontend + API implementation |
| **DevAge Agents** | `agents.yaml` (this directory) | Orchestration configs for Read |
| **Platform** | `docs/PLATFORM_MODEL.md` | Read is built ON this platform |
| **Monetization** | `monetization/` | Read pricing tiers defined here |

---

## Integration with Bus v3

All Read operations flow through Bus v3:

```
User Request (apps/read/api)
  ↓ (generates DIRECTIVE)
DevAge/projects/read agents (orchestrator)
  ↓ (routes to specialized agent)
Specialized Agent (generator/analyzer)
  ↓ (posts STATUS with results)
apps/read/api (receives STATUS)
  ↓
User sees result
```

See `flows.md` for detailed coordination patterns.

---

## Experiments

Read-related H-experiments live in `experiments/` subdirectory.

**Naming Convention:** `H{number}_read_{feature}.md`

**Example:**
- `H031_read_image_quality.md` - Test Imagen 3 vs Imagen 2 for illustrations
- `H032_read_tts_naturalness.md` - Measure user preference for TTS voice options

---

## Quick Links

- **Product Spec:** `../../docs/READ_PROJECT_SPECIFICATION.md`
- **Platform Model:** `../../docs/PLATFORM_MODEL.md`
- **Monetization:** `../../monetization/README.md`
- **Application Code:** `../../apps/read/`

---

## Status

- ✅ Project structure created (2025-11-15)
- ⏳ Agent configs (in progress)
- ⏳ Flow documentation (planned)
- ⏳ H-experiments (planned for Phase 2)
