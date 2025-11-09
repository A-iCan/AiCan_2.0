# Core Subagents Framework with Claude Agent SDK

**Date**: 2025-10-28
**Status**: 🚀 **PHASE B RESTORATION IN PROGRESS**
**Correlation ID**: cc-core-subagents-framework-20251028

---

## Executive Summary

**Objective**: Restore all core subagents with Claude Agent SDK integration and optimal LLM model assignment per role.

**Core Agents to Restore**:
1. **deployment_agent.py** - Vercel/n8n deployments
2. **autonomous_code_improver.py** - Code auto-enhancement
3. **code_coordinator.py** - Coordinate code operations (research needed)
4. **base.py** - Base agent class for all agents

**Enhancement Strategy**:
- Integrate Claude Agent SDK for structured tool use
- Assign optimal Claude model per agent role
- Implement fail-fast error handling (from AiDSM)
- Add bus coordination protocol
- Async-first architecture

---

## LLM Model Selection by Agent Role

### **Model Tier 1: Claude 3.5 Sonnet (Heavy Reasoning)**
**Best for**: Complex analysis, code review, strategic decisions

**Agents**:
- **autonomous_code_improver.py** - Needs deep code analysis & refactoring logic
- **code_coordinator.py** - Orchestrates multiple code operations
- **dsm_audit_coordinator.py** - Interprets audit data, makes recommendations

**Why Sonnet**:
- Advanced reasoning capabilities
- Excels at code analysis
- Strong at multi-step task coordination
- Cost-effective for frequent use

### **Model Tier 2: Claude 3 Opus (Max Capability)**
**Best for**: Novel problems, high-stakes decisions, complex planning

**Agents**:
- **deployment_agent.py** - Coordinates multi-target deployments, rollbacks
- **Master Orchestrator** - Strategic coordination across all agents

**Why Opus**:
- Maximum reasoning depth
- Handles edge cases better
- Better for deployment safety decisions
- Used for critical path operations

### **Model Tier 3: Claude 3 Haiku (Fast, Efficient)**
**Best for**: Monitoring, simple decisions, high-frequency operations

**Agents**:
- **gumroad_sale_listener.py** - Monitor for sales (simple check)
- **dsm_audit_coordinator.py** (polling) - Check audit status
- **pr_creator_jwt.py** - Create PR from validated directive

**Why Haiku**:
- Extremely fast (perfect for daemon polling)
- Cost-efficient for high-frequency calls
- Sufficient for structured operations
- Good for monitoring/alerting

---

## Agent Architecture with Claude SDK

### **Base Agent Class** (enhanced)

```python
# aican/agents/base.py structure:

from anthropic import Anthropic
from abc import ABC, abstractmethod
import asyncio
import json
from dataclasses import dataclass
from enum import Enum

class ModelTier(Enum):
    HAIKU = "claude-3-5-haiku-20241022"
    SONNET = "claude-3-5-sonnet-20241022"
    OPUS = "claude-3-opus-20250219"

@dataclass
class AgentConfig:
    """Config for each agent"""
    name: str
    model: ModelTier
    role: str
    tools: List[Dict]  # Claude SDK tools
    max_retries: int = 3
    timeout_seconds: int = 30
    fail_fast: bool = True  # From AiDSM

class BaseAgent(ABC):
    """Base class for all agents with Claude SDK integration"""

    def __init__(self, config: AgentConfig):
        self.config = config
        self.client = Anthropic()
        self.conversation_history = []
        self.failed_fast = False  # Fail-fast tracking

    async def execute_with_tools(
        self,
        prompt: str,
        tools: List[Dict] = None
    ) -> Dict:
        """Execute task using Claude with tool use"""

        # Fail-fast: check if agent should proceed
        if self.failed_fast and self.config.fail_fast:
            return {"status": "skipped", "reason": "Agent in fail-fast mode"}

        try:
            response = self.client.messages.create(
                model=self.config.model.value,
                max_tokens=4096,
                tools=tools or self.config.tools,
                messages=self.conversation_history + [
                    {"role": "user", "content": prompt}
                ]
            )

            # Process tool use if needed
            if response.stop_reason == "tool_use":
                return await self._handle_tool_use(response)

            # Extract text response
            text_response = next(
                (block.text for block in response.content if hasattr(block, 'text')),
                ""
            )

            return {
                "status": "success",
                "response": text_response,
                "usage": response.usage.model_dump() if response.usage else {}
            }

        except Exception as e:
            # Fail-fast error handling
            self.failed_fast = True
            return {
                "status": "failed",
                "error": str(e),
                "fail_fast_triggered": True
            }

    async def _handle_tool_use(self, response):
        """Handle tool use in response"""
        # Implement tool execution (deploy, review, etc)
        pass

    @abstractmethod
    async def run(self) -> Dict:
        """Main execution loop for agent"""
        pass
```

---

## Specific Agent Implementations

### **1. deployment_agent.py** (CLAUDE 3 OPUS)

```python
class DeploymentAgent(BaseAgent):
    """
    Deployment Agent - High-stakes multi-target deployments
    Model: Claude 3 Opus (max reasoning for safety)
    Responsibility: Vercel, n8n, Kubernetes deployments with rollback
    """

    TOOLS = [
        {
            "name": "deploy_to_vercel",
            "description": "Deploy web artifacts to Vercel",
            "input_schema": {...}
        },
        {
            "name": "deploy_to_n8n",
            "description": "Deploy workflows to n8n",
            "input_schema": {...}
        },
        {
            "name": "execute_rollback",
            "description": "Safely rollback previous deployment",
            "input_schema": {...}
        },
        {
            "name": "post_deployment_verify",
            "description": "Verify deployment health",
            "input_schema": {...}
        }
    ]

    async def run(self):
        """Execute deployment workflow"""

        # Get pending deployment from bus
        deployment_request = await self.bus.get_latest_directive(
            type="DEPLOYMENT_REQUEST"
        )

        if not deployment_request:
            return {"status": "idle"}

        # Prompt Opus for safe deployment planning
        planning_prompt = f"""
        Analyze this deployment request and create a safe deployment plan:
        {json.dumps(deployment_request, indent=2)}

        Consider:
        1. Pre-deployment checks (tests, builds, linting passed?)
        2. Deployment targets (Vercel? n8n? Kubernetes?)
        3. Rollback plan (what if it fails?)
        4. Health verification (how to verify success?)
        5. Notifications (who needs to know?)

        Use the deployment tools to execute safely.
        """

        return await self.execute_with_tools(
            planning_prompt,
            tools=self.TOOLS
        )
```

### **2. autonomous_code_improver.py** (CLAUDE 3.5 SONNET)

```python
class AutonomousCodeImprover(BaseAgent):
    """
    Autonomous Code Improver - Deep code analysis & refactoring
    Model: Claude 3.5 Sonnet (advanced reasoning, cost-efficient)
    Responsibility: Review PRs, suggest improvements, auto-enhance code
    """

    TOOLS = [
        {
            "name": "analyze_code",
            "description": "Deep analysis of code quality, performance, security",
            "input_schema": {...}
        },
        {
            "name": "generate_improvements",
            "description": "Generate specific code improvements",
            "input_schema": {...}
        },
        {
            "name": "create_pr",
            "description": "Create PR with improvements",
            "input_schema": {...}
        },
        {
            "name": "run_tests",
            "description": "Run test suite against improvements",
            "input_schema": {...}
        }
    ]

    async def run(self):
        """Continuously improve codebase"""

        # Watch for PRs to review
        pending_prs = await self.bus.get_items(
            type="PR_REVIEW_REQUEST"
        )

        results = []

        for pr in pending_prs:
            analysis_prompt = f"""
            Analyze this PR for improvements:
            {json.dumps(pr, indent=2)}

            Evaluate:
            1. Code quality (readability, complexity, maintainability)
            2. Performance (algorithms, data structures, caching)
            3. Security (injection vulnerabilities, auth, validation)
            4. Testing (coverage, edge cases)
            5. Documentation (comments, docstrings)

            Generate specific improvements and create a PR.
            """

            result = await self.execute_with_tools(
                analysis_prompt,
                tools=self.TOOLS
            )
            results.append(result)

        return {"analyzed_prs": len(results), "results": results}
```

### **3. gumroad_sale_listener.py** (CLAUDE 3 HAIKU)

```python
class GumroadSaleListener(BaseAgent):
    """
    Gumroad Sale Listener - Monitor for sales events
    Model: Claude 3 Haiku (fast, efficient polling)
    Responsibility: Check Gumroad API, track sales, post to bus
    """

    TOOLS = [
        {
            "name": "check_gumroad_api",
            "description": "Poll Gumroad API for new sales",
            "input_schema": {...}
        },
        {
            "name": "process_sale_event",
            "description": "Process and log sale event",
            "input_schema": {...}
        },
        {
            "name": "update_revenue_tracker",
            "description": "Update revenue tracking metrics",
            "input_schema": {...}
        }
    ]

    async def run(self):
        """Daemon: continuously monitor Gumroad"""

        while True:
            # Quick check for new sales
            check_prompt = """
            Check Gumroad API for new sales events since last check.
            Use tools to:
            1. Query API
            2. Process any new sales
            3. Update revenue tracker
            4. Post events to bus
            """

            result = await self.execute_with_tools(
                check_prompt,
                tools=self.TOOLS
            )

            # Haiku is fast, so polling frequency can be high
            await asyncio.sleep(30)  # Poll every 30 seconds
```

---

## Claude Agent SDK Integration Features

### **Tool Use Pattern**
```python
# All agents follow this pattern:
1. Send prompt with available tools to Claude
2. Claude decides which tools to use
3. Agent executes tool calls (via integration)
4. Results returned to Claude for next action
5. Claude generates final response or next decision
```

### **Fail-Fast from AiDSM**
```python
# When agent fails:
1. Mark agent as failed_fast=True
2. Skip subsequent attempts (no retry spam)
3. Post error to bus with correlation ID
4. Let other agents handle or escalate
5. Try again on next daemon cycle (exponential backoff)
```

### **Bus Coordination**
```python
# All agents coordinate via bus:
- Listen for directives (DEPLOYMENT_REQUEST, PR_REVIEW_REQUEST, etc)
- Post results with correlation IDs
- Use async patterns (non-blocking)
- Respect fail-fast signals from other agents
```

---

## Agent Roles & Responsibilities Matrix

| Agent | Model | Freq | Latency | Tools | Bus Events |
|-------|-------|------|---------|-------|-----------|
| deployment_agent | Opus | <5/day | 30-60s | deploy, rollback, verify | DEPLOYMENT_REQUEST |
| autonomous_code_improver | Sonnet | 5-20/day | 10-30s | analyze, generate, test | PR_REVIEW_REQUEST |
| code_coordinator | Sonnet | 10-50/day | 5-15s | plan, coordinate, monitor | CODE_TASK |
| gumroad_sale_listener | Haiku | 60+/day | 1-3s | check_api, process, track | SALE_EVENT |
| dsm_audit_coordinator | Sonnet | 5-10/day | 10-20s | audit, analyze, report | AUDIT_REQUEST |
| pr_creator_jwt | Haiku | 20+/day | 2-5s | create_pr, validate, notify | PR_CREATE_REQUEST |

---

## Installation & Dependencies

### **Claude Agent SDK**
```bash
pip install anthropic anthropic-cli
```

### **Required Environment Variables**
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
export DEPLOYMENT_TARGET_VERCEL="true"
export DEPLOYMENT_TARGET_N8N="true"
export GUMROAD_API_KEY="..."
export BUS_PATH="/Users/nguythe/DevAge/bus/message_bus.jsonl"
```

### **Python Dependencies** (aican/requirements.txt)
```
anthropic>=1.45.0
pydantic>=2.0.0
aiohttp>=3.10.0
requests>=2.31.0
python-dotenv>=1.0.0
```

---

## Startup & Daemon Management

### **Start All Agents (aican/agents/start_all.py)**
```python
import asyncio
import subprocess
from pathlib import Path

AGENTS = [
    ("pr_creator_jwt.py", "daemon"),
    ("dsm_audit_coordinator.py", "daemon"),
    ("gumroad_sale_listener.py", "daemon"),
    ("autonomous_code_improver.py", "daemon"),
    ("code_coordinator.py", "daemon"),
    ("deployment_agent.py", "daemon"),
]

async def start_all_agents():
    """Start all agents as background daemons"""

    agent_dir = Path(__file__).parent

    for agent_file, mode in AGENTS:
        agent_path = agent_dir / agent_file

        if agent_path.exists():
            # Start as daemon
            subprocess.Popen(
                ["python3", str(agent_path), f"--{mode}"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True
            )
            print(f"✅ Started {agent_file}")
        else:
            print(f"❌ Not found: {agent_file}")

if __name__ == "__main__":
    asyncio.run(start_all_agents())
```

---

## Health Monitoring & Metrics

### **Agent Health Check**
```python
# Each agent reports health metrics to bus every 60s:
{
    "type": "AGENT_HEALTH",
    "from": "deployment_agent",
    "metrics": {
        "model": "claude-3-opus-20250219",
        "uptime_seconds": 3600,
        "requests_processed": 12,
        "errors": 0,
        "fail_fast_active": false,
        "avg_latency_ms": 2400,
        "last_task": "deployment_successful"
    }
}
```

---

## Next Steps: Implementation Order

### **Phase 1: Restore Core Agents (TODAY)**
1. ✅ Review deployment_agent.py (already reviewed above)
2. ⏳ Restore autonomous_code_improver.py
3. ⏳ Restore code_coordinator.py
4. ⏳ Restore base.py

### **Phase 2: Claude SDK Integration (TODAY)**
1. ⏳ Update base.py with Anthropic client
2. ⏳ Add tool definitions to each agent
3. ⏳ Implement execute_with_tools() method
4. ⏳ Add fail-fast error handling

### **Phase 3: Testing & Startup (TODAY)**
1. ⏳ Test agent imports
2. ⏳ Create startup script (start_all.py)
3. ⏳ Launch all agents as daemons
4. ⏳ Verify health checks on bus

---

## Success Criteria

✅ **By end of Phase B**:
- [ ] All 6 core agents restored from git
- [ ] Claude SDK integrated into base.py
- [ ] Model assignment per role implemented
- [ ] All agents starting cleanly as daemons
- [ ] Health metrics posting to bus
- [ ] Bus coordination protocol working
- [ ] Fail-fast mechanism operational
- [ ] Zero crashes in first 1 hour

---

**Status**: 🚀 **READY FOR IMPLEMENTATION**
**Coordinator**: CC (Code Coordinator)
**Timestamp**: 2025-10-28T09:20:00Z

