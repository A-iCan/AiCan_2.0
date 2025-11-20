"""
Google Jules Orchestrator - AiCan Agent Coordination Service

Integrates Google Jules API with AiCan's agent architecture (H59/H60/H61),
financial guardrails, and Team Bus coordination system.

Architecture:
- Cloud Run service (continuous operation)
- Jules API client (Google Cloud VM execution)
- Financial guardrails ($0.15/task, 40% margin floor)
- Team Bus integration (Issue #216 SSOT)
- AiDSM phase tracking (H→E→X→V→S→P→R)

Authority: GG (Lead Strategist)
Priority: P0 (Infrastructure Foundation)
"""

import os
import sys
import json
import time
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum

from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from github import Github, GithubException
from google.cloud import secretmanager
import httpx

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# Import financial guardrails
try:
    from DevAge.orchestrator.financial_guardrails import (
        FinancialGuardrailSystem,
        TaskFinancialSpec,
        BillingModel,
        create_financial_guardrails
    )
except ImportError:
    # Fallback if running standalone
    FinancialGuardrailSystem = None
    TaskFinancialSpec = None

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(title="Google Jules Orchestrator", version="1.0.0")

# Configuration
PROJECT_ID = os.getenv("GCP_PROJECT_ID", "gen-lang-client-0749691400")
REPO_NAME = "A-iCan/AiCan_2.0"
TEAM_BUS_ISSUE = 216
JULES_API_BASE = "https://jules.googleapis.com/v1alpha"
JULES_LABELS = ["jules", "aican-agent", "H59", "H60", "H61", "H62"]


class AiDSMPhase(str, Enum):
    """AiDSM lifecycle phases"""
    HYPOTHESIS = "H"
    EXPERIMENT = "E"
    EXECUTION = "X"
    VALIDATION = "V"
    SYNTHESIS = "S"
    PRODUCTION = "P"
    RETROSPECTIVE = "R"


class TaskPriority(str, Enum):
    """Task priority levels"""
    P0_CRITICAL = "P0"
    P1_HIGH = "P1"
    P2_MEDIUM = "P2"
    P3_LOW = "P3"


@dataclass
class JulesSessionConfig:
    """Configuration for Jules session creation"""
    prompt: str
    source_context: Dict[str, Any]
    title: str
    session_id: Optional[str] = None
    automation_mode: str = "AUTO_CREATE_PR"
    starting_branch: str = "main"
    max_cost_usd: float = 0.15
    timeout_seconds: int = 300


@dataclass
class AgentTask:
    """AiCan agent task specification"""
    task_id: str
    issue_number: int
    hypothesis_id: str  # H59, H60, H61, etc.
    phase: AiDSMPhase
    priority: TaskPriority
    title: str
    description: str
    labels: List[str]
    estimated_tokens: int = 10000
    max_cost_usd: float = 0.15
    assigned_agent: Optional[str] = None  # "jules", "h59", "h60", "h61"

    # Execution tracking
    status: str = "pending"
    jules_session_id: Optional[str] = None
    pr_number: Optional[int] = None
    created_at: Optional[str] = None
    completed_at: Optional[str] = None
    actual_cost_usd: float = 0.0


class JulesOrchestrator:
    """Google Jules API Orchestrator with AiCan Integration"""

    def __init__(self):
        self.github_token = self._get_secret("GH_TOKEN")
        self.jules_api_key = self._get_secret("JULES_API_KEY", required=False) or os.getenv("JULES_API_KEY")

        self.gh = Github(self.github_token)
        self.repo = self.gh.get_repo(REPO_NAME)

        # Initialize financial guardrails
        if FinancialGuardrailSystem:
            self.guardrails = create_financial_guardrails(
                max_cost_per_task_usd=0.15,
                margin_floor_pct=40.0
            )
        else:
            logger.warning("Financial guardrails not available - running without cost enforcement")
            self.guardrails = None

        # HTTP client for Jules API
        self.http_client = httpx.AsyncClient(timeout=30.0)

        logger.info(f"Jules Orchestrator initialized for repo: {REPO_NAME}")

    def _get_secret(self, secret_name: str, required: bool = True) -> Optional[str]:
        """Retrieve secret from GCP Secret Manager"""
        try:
            client = secretmanager.SecretManagerServiceClient()
            name = f"projects/{PROJECT_ID}/secrets/{secret_name}/versions/latest"
            response = client.access_secret_version(request={"name": name})
            return response.payload.data.decode("UTF-8")
        except Exception as e:
            if required:
                logger.error(f"Failed to get required secret {secret_name}: {e}")
                raise
            else:
                logger.warning(f"Optional secret {secret_name} not found: {e}")
                return None

    async def create_jules_session(self, config: JulesSessionConfig) -> Dict[str, Any]:
        """
        Create a Jules session via Google Jules API

        API Reference: https://jules.googleapis.com/v1alpha/sessions
        """
        if not self.jules_api_key:
            raise ValueError("JULES_API_KEY not configured - cannot create Jules sessions")

        url = f"{JULES_API_BASE}/sessions"
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.jules_api_key
        }

        payload = {
            "prompt": config.prompt,
            "sourceContext": config.source_context,
            "title": config.title,
            "automationMode": config.automation_mode
        }

        logger.info(f"Creating Jules session: {config.title}")

        try:
            response = await self.http_client.post(url, json=payload, headers=headers)
            response.raise_for_status()

            session_data = response.json()
            logger.info(f"Jules session created: {session_data.get('id', 'unknown')}")

            return session_data
        except httpx.HTTPStatusError as e:
            logger.error(f"Jules API error: {e.response.status_code} - {e.response.text}")
            raise HTTPException(status_code=e.response.status_code, detail=f"Jules API error: {e.response.text}")
        except Exception as e:
            logger.error(f"Failed to create Jules session: {e}")
            raise

    async def get_jules_session_status(self, session_id: str) -> Dict[str, Any]:
        """Poll Jules session status"""
        if not self.jules_api_key:
            raise ValueError("JULES_API_KEY not configured")

        url = f"{JULES_API_BASE}/sessions/{session_id}"
        headers = {"X-Goog-Api-Key": self.jules_api_key}

        try:
            response = await self.http_client.get(url, headers=headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to get Jules session status: {e}")
            raise

    def parse_agent_task_from_issue(self, issue) -> Optional[AgentTask]:
        """Parse GitHub issue into AgentTask"""
        labels = [label.name for label in issue.labels]

        # Check if it's a Jules/AiCan task
        if not any(label in JULES_LABELS for label in labels):
            return None

        # Determine hypothesis ID and phase
        hypothesis_id = None
        phase = AiDSMPhase.HYPOTHESIS

        for label in labels:
            if label.startswith("H") and label[1:].isdigit():
                hypothesis_id = label
            if label in ["E", "X", "V", "S", "P", "R"]:
                phase = AiDSMPhase(label)

        # Determine priority
        priority = TaskPriority.P1_HIGH
        for label in labels:
            if label in ["P0", "P1", "P2", "P3"]:
                priority = TaskPriority(label)
                break

        # Generate task ID
        task_id = f"{hypothesis_id or 'task'}-{issue.number}-{int(time.time())}"

        return AgentTask(
            task_id=task_id,
            issue_number=issue.number,
            hypothesis_id=hypothesis_id or "unknown",
            phase=phase,
            priority=priority,
            title=issue.title,
            description=issue.body or "",
            labels=labels,
            created_at=datetime.utcnow().isoformat() + "Z"
        )

    def check_financial_eligibility(self, task: AgentTask) -> bool:
        """Check if task passes financial guardrails"""
        if not self.guardrails or not TaskFinancialSpec:
            logger.warning("No guardrails - approving by default")
            return True

        spec = TaskFinancialSpec(
            task_id=task.task_id,
            estimated_tokens=task.estimated_tokens,
            hypothesis_id=task.hypothesis_id,
            phase=task.phase.value,
            allow_ppt_fallback=False,  # Subscription model only
            max_cost_usd=task.max_cost_usd,
            priority=task.priority.value
        )

        decision = self.guardrails.is_task_eligible_for_dispatch(spec)

        if not decision.approved:
            logger.warning(f"Task {task.task_id} rejected by financial guardrails: {decision.reason}")
            self.post_to_team_bus(
                f"🚫 Task {task.task_id} blocked by financial guardrails",
                {
                    "type": "FINANCIAL_BLOCK",
                    "task_id": task.task_id,
                    "reason": decision.reason,
                    "escalation": decision.escalation_severity.value if decision.escalation_severity else None
                }
            )
            return False

        if decision.warnings:
            logger.warning(f"Task {task.task_id} warnings: {decision.warnings}")

        return True

    async def execute_jules_task(self, task: AgentTask) -> Dict[str, Any]:
        """Execute task via Jules API"""

        # Check financial eligibility
        if not self.check_financial_eligibility(task):
            return {
                "status": "blocked",
                "reason": "financial_guardrails",
                "task_id": task.task_id
            }

        # Prepare Jules session config
        jules_config = JulesSessionConfig(
            prompt=f"""Task: {task.title}

Hypothesis: {task.hypothesis_id}
Phase: {task.phase.value}
Priority: {task.priority.value}

Description:
{task.description}

Requirements:
1. Follow AiCan coding standards (see AGENTS.md)
2. Include comprehensive tests
3. Respect financial guardrails (max cost: ${task.max_cost_usd})
4. Post updates to Team Bus (Issue #{TEAM_BUS_ISSUE})
5. Create PR with clear description

Execute this task and report results.""",
            source_context={
                "source": f"sources/github/{REPO_NAME}",
                "githubRepoContext": {
                    "startingBranch": "main"
                }
            },
            title=f"[{task.hypothesis_id}] {task.title}",
            max_cost_usd=task.max_cost_usd
        )

        # Create Jules session
        session_data = await self.create_jules_session(jules_config)
        task.jules_session_id = session_data.get("id")
        task.status = "running"

        # Post to Team Bus
        self.post_to_team_bus(
            f"🤖 Jules session started for {task.hypothesis_id}",
            {
                "type": "JULES_SESSION_START",
                "task_id": task.task_id,
                "session_id": task.jules_session_id,
                "hypothesis": task.hypothesis_id,
                "phase": task.phase.value,
                "estimated_cost": task.max_cost_usd
            }
        )

        return {
            "status": "started",
            "session_id": task.jules_session_id,
            "task_id": task.task_id
        }

    def post_to_team_bus(self, message: str, metadata: Optional[Dict] = None):
        """Post update to Team Bus (Issue #216)"""
        try:
            issue = self.repo.get_issue(TEAM_BUS_ISSUE)
            timestamp = datetime.utcnow().isoformat() + "Z"

            comment = f"""## 🤖 Jules Orchestrator Update

**Timestamp:** {timestamp}
**From:** Google Jules Orchestrator (Cloud Run)

{message}

---
```json
{json.dumps(metadata or {}, indent=2)}
```
"""
            issue.create_comment(comment)
            logger.info(f"Posted to Team Bus: {message}")
        except Exception as e:
            logger.error(f"Failed to post to Team Bus: {e}")

    def scan_for_tasks(self) -> List[AgentTask]:
        """Scan repository for Jules/AiCan tasks"""
        tasks = []
        try:
            # Scan for issues with Jules labels
            for label in JULES_LABELS:
                issues = self.repo.get_issues(state="open", labels=[label])
                for issue in issues:
                    # Skip if already has PR
                    if issue.pull_request:
                        continue

                    task = self.parse_agent_task_from_issue(issue)
                    if task:
                        tasks.append(task)

            logger.info(f"Found {len(tasks)} pending Jules/AiCan tasks")
        except Exception as e:
            logger.error(f"Failed to scan for tasks: {e}")

        return tasks

    async def run_orchestration_cycle(self):
        """Run one orchestration cycle"""
        logger.info("Starting Jules orchestration cycle...")

        tasks = self.scan_for_tasks()

        results = []
        for task in tasks:
            try:
                result = await self.execute_jules_task(task)
                results.append(result)

                # Rate limiting
                await asyncio.sleep(5)
            except Exception as e:
                logger.error(f"Failed to execute task {task.task_id}: {e}")
                results.append({
                    "status": "error",
                    "task_id": task.task_id,
                    "error": str(e)
                })

        if results:
            summary = f"Orchestration cycle complete: {len(results)} tasks processed"
            self.post_to_team_bus(summary, {"results": results})

        logger.info("Orchestration cycle complete")
        return results

    def get_health_status(self) -> Dict[str, Any]:
        """Get orchestrator health status"""
        status = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "repo": REPO_NAME,
            "team_bus_issue": TEAM_BUS_ISSUE,
            "jules_api_configured": bool(self.jules_api_key),
            "github_connected": True,
            "guardrails_enabled": self.guardrails is not None
        }

        if self.guardrails:
            status["financial_health"] = self.guardrails.get_financial_health_status()

        return status


# Global orchestrator instance
orchestrator: Optional[JulesOrchestrator] = None


def init_orchestrator():
    """Initialize orchestrator on startup"""
    global orchestrator
    try:
        orchestrator = JulesOrchestrator()
        logger.info("Jules Orchestrator initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize orchestrator: {e}")
        raise


# Background scheduler
async def run_scheduler():
    """Run orchestration cycles on schedule"""
    while True:
        try:
            if orchestrator:
                await orchestrator.run_orchestration_cycle()
        except Exception as e:
            logger.error(f"Orchestration cycle error: {e}")

        # Wait 5 minutes between cycles
        await asyncio.sleep(300)


# FastAPI endpoints
@app.on_event("startup")
async def startup_event():
    """Initialize on startup"""
    init_orchestrator()
    # Start background scheduler
    asyncio.create_task(run_scheduler())
    logger.info("Background scheduler started (5-minute cycles)")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not initialized")

    return JSONResponse(orchestrator.get_health_status())


@app.post("/trigger")
async def trigger_orchestration(background_tasks: BackgroundTasks):
    """Manually trigger orchestration cycle"""
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not initialized")

    background_tasks.add_task(orchestrator.run_orchestration_cycle)
    return {"status": "triggered", "message": "Orchestration cycle started"}


@app.post("/execute-task/{issue_number}")
async def execute_specific_task(issue_number: int):
    """Execute a specific task by issue number"""
    if not orchestrator:
        raise HTTPException(status_code=503, detail="Orchestrator not initialized")

    try:
        issue = orchestrator.repo.get_issue(issue_number)
        task = orchestrator.parse_agent_task_from_issue(issue)

        if not task:
            raise HTTPException(status_code=400, detail="Issue is not a Jules/AiCan task")

        result = await orchestrator.execute_jules_task(task)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/status")
async def get_status():
    """Get current orchestrator status"""
    if not orchestrator:
        return {"status": "not_initialized"}

    try:
        tasks = orchestrator.scan_for_tasks()
        return {
            "status": "running",
            "pending_tasks": len(tasks),
            "tasks": [asdict(t) for t in tasks[:10]],  # First 10 tasks
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.get("/financial-status")
async def get_financial_status():
    """Get financial guardrails status"""
    if not orchestrator or not orchestrator.guardrails:
        raise HTTPException(status_code=503, detail="Financial guardrails not available")

    return JSONResponse(orchestrator.guardrails.get_financial_health_status())


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8080)))
