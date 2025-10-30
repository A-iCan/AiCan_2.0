# AiCan Agent Architecture - Unified Agent System

## Quick Start

**To find any agent**: Use the registry!

```bash
python3 -c "from agent_loader import AgentRegistry; r = AgentRegistry(); print(r.list_agents())"
```

**To load a specific agent**:

```python
from agent_loader import AgentRegistry
registry = AgentRegistry()
cc = registry.get_agent("CC")
ccs_01 = registry.get_agent("CCs_01")
```

## Directory Structure

```
agents/
├── core/                    # CORE AGENTS (7) - Active when user interface is active
├── subagents/              # CORE SUBAGENTS (20+) - Autonomous 24/7
│   ├── ccs/               # Code Quality/Coordination subagents
│   ├── cus/               # User Workflow subagents
│   ├── ggs/               # Gemini/Growth subagents
│   ├── cgs/               # Content/Growth subagents
│   ├── cds/               # Deployment subagents
│   └── ghs/               # GitHub subagents
├── infrastructure/         # Monitoring, budgeting, logging, supervision
├── specialized/           # Specialized autonomous agents
├── backups/              # Archived versions (2025-10-22 consolidation, etc.)
├── tests/                # Agent tests
├── registry.json         # SINGLE SOURCE OF TRUTH - All agents listed here
├── agent_loader.py       # Automatic agent discovery and loading
└── README.md            # This file
```

## Core Agents (User-Interface Active)

- **CC** (Claude Code) - Code orchestrator & execution
- **CD** (Claude Desktop) - Strategic deployment & architecture
- **CG** (Claude Growth) - Monetization & content
- **GG** (Gemini Growth) - Gemini-based orchestration
- **GH** (GitHub Helper) - GitHub integration
- **CU** (Cursor User) - User workflow execution
- **TU** (User Proxy) - Offline user proxy agent (NOT orchestrator)

## Core Subagents (Autonomous 24/7)

- **CCs** (8 instances) - Code quality, compliance, statistical analysis
- **CUs** (3 instances) - Workflow, command watchdog, revenue optimization
- **GGs** (1 instance) - Coordination
- **CGs** (1 instance) - Research
- **CDs** (1 instance) - Strategic deployment
- **GHs** (1 instance) - GitHub integration

## Multi-Session Support

System automatically spawns instances for concurrent operations:
- CC → CC1 → CC2 → CCN (concurrent Claude Code sessions)
- CU → CU1 → CU2 → CUN (concurrent Cursor User sessions)

## Documentation

- `registry.json` - Complete agent inventory with metadata
- `agent_loader.py` - Auto-discovery system
- Individual agent docs in `/docs/agents/`

## No More Deep Searching!

Before: "Where is agent CCs_01? Is it in backup? experiments? s23g?"
After: `registry.get_agent("CCs_01")` - Done!

---

Generated: 2025-10-29 | Last Updated: 2025-10-29
