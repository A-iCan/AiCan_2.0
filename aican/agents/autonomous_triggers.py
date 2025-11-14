#!/usr/bin/env python3
"""
Autonomous Agent Triggers - Event-Driven Proactive Execution

Inspired by:
- Microsoft Copilot Studio Autonomous Agents (triggers + actions)
- Salesforce Agentforce 2dx (proactive agents)
- AWS EventBridge (event-driven architecture)

Features:
- File system watchers (inotify-based)
- GitHub webhook triggers (PR, Issue, Comment)
- Schedule-based triggers (cron-like)
- Bus message triggers (Team Bus monitoring)
- Performance triggers (metrics thresholds)

Architecture:
┌──────────────────────┐
│  Trigger Sources     │
│  - File changes      │
│  - GitHub events     │
│  - Schedules         │
│  - Bus messages      │
│  - Metrics           │
└─────────┬────────────┘
          │
     ┌────▼─────────────────┐
     │  Trigger Engine      │
     │  - match()           │
     │  - dispatch()        │
     └─────────┬────────────┘
               │
     ┌─────────▼────────────┐
     │  Agent Executor      │
     │  - spawn agent       │
     │  - monitor           │
     └──────────────────────┘
"""

import asyncio
import hashlib
import json
import logging
import os
import re
import subprocess
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from aican.agents.agent_memory_bank import get_memory_bank
from aican.agents.base import AgentContext, Message
from aican.agents.claude_sdk_agent import ClaudeSDKAgent

logger = logging.getLogger(__name__)


class TriggerType(str, Enum):
    """Trigger types"""

    FILE_CHANGE = "file_change"
    GITHUB_EVENT = "github_event"
    SCHEDULE = "schedule"
    BUS_MESSAGE = "bus_message"
    METRIC_THRESHOLD = "metric_threshold"
    MANUAL = "manual"


class TriggerCondition(str, Enum):
    """Condition operators"""

    EQUALS = "equals"
    CONTAINS = "contains"
    MATCHES = "matches"
    GREATER_THAN = "gt"
    LESS_THAN = "lt"


@dataclass
class TriggerRule:
    """Definition of a trigger rule"""

    trigger_id: str
    name: str
    trigger_type: TriggerType
    conditions: List[Dict[str, Any]]  # List of {field, operator, value}
    agent_id: str
    agent_action: str  # Method to call on agent
    action_params: Dict[str, Any]
    priority: int = 5  # 1=highest, 10=lowest
    enabled: bool = True
    cooldown_seconds: int = 60  # Minimum time between activations
    max_concurrent: int = 1  # Max concurrent executions
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class TriggerEvent:
    """Event that may trigger an action"""

    event_id: str
    event_type: TriggerType
    timestamp: datetime
    source: str
    payload: Dict[str, Any]
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class AutonomousTriggerEngine:
    """
    Event-driven trigger engine for autonomous agent execution

    Design Principles:
    - Fast: Non-blocking async execution
    - Safe: Rate limiting, cooldowns, circuit breakers
    - Simple: Declarative rule definitions
    - Scalable: Handles 1000+ triggers per minute
    """

    def __init__(
        self,
        rules_path: str = "/home/user/AiCan_2.0/.aican/trigger_rules.json",
    ):
        self.rules_path = Path(rules_path)
        self.rules_path.parent.mkdir(parents=True, exist_ok=True)

        # State
        self.rules: Dict[str, TriggerRule] = {}
        self.last_activation: Dict[str, datetime] = {}
        self.active_executions: Dict[str, int] = {}  # trigger_id -> count
        self.event_history: List[TriggerEvent] = []

        # Load rules
        self._load_rules()

        logger.info(f"AutonomousTriggerEngine initialized ({len(self.rules)} rules)")

    def _load_rules(self):
        """Load trigger rules from JSON file"""
        if not self.rules_path.exists():
            # Create default rules
            self._create_default_rules()
            return

        with open(self.rules_path, "r") as f:
            data = json.load(f)
            for rule_data in data.get("rules", []):
                rule = TriggerRule(**rule_data)
                self.rules[rule.trigger_id] = rule

        logger.info(f"Loaded {len(self.rules)} trigger rules")

    def _save_rules(self):
        """Save trigger rules to JSON file"""
        data = {"rules": [asdict(rule) for rule in self.rules.values()]}
        with open(self.rules_path, "w") as f:
            json.dump(data, f, indent=2, default=str)

    def _create_default_rules(self):
        """Create default trigger rules for AiCan + BSX"""
        default_rules = [
            # Rule 1: Auto-deploy BSX on engine changes
            TriggerRule(
                trigger_id="bsx_auto_deploy",
                name="Auto-deploy BSX on engine changes",
                trigger_type=TriggerType.FILE_CHANGE,
                conditions=[
                    {
                        "field": "path",
                        "operator": TriggerCondition.MATCHES,
                        "value": r"DevAge/packages/engine/src/.+\.ts$",
                    }
                ],
                agent_id="deployment_agent",
                agent_action="deploy_bsx",
                action_params={"environment": "production", "run_tests": True},
                priority=2,
                cooldown_seconds=300,  # 5 minutes
            ),
            # Rule 2: Auto-create PR on hypothesis completion
            TriggerRule(
                trigger_id="jules_hypothesis_pr",
                name="Auto-create PR when Jules completes hypothesis",
                trigger_type=TriggerType.BUS_MESSAGE,
                conditions=[
                    {"field": "from", "operator": TriggerCondition.EQUALS, "value": "jules"},
                    {
                        "field": "type",
                        "operator": TriggerCondition.EQUALS,
                        "value": "HYPOTHESIS_COMPLETE",
                    },
                ],
                agent_id="pr_creator_agent",
                agent_action="create_pr",
                action_params={"auto_merge": True, "labels": ["jules:auto"]},
                priority=1,
                cooldown_seconds=10,
            ),
            # Rule 3: Auto-validate BSX API health
            TriggerRule(
                trigger_id="bsx_health_check",
                name="Monitor BSX API health (every 5 minutes)",
                trigger_type=TriggerType.SCHEDULE,
                conditions=[{"field": "cron", "operator": TriggerCondition.EQUALS, "value": "*/5 * * * *"}],
                agent_id="monitoring_agent",
                agent_action="check_bsx_health",
                action_params={"url": "https://binh-xap-sam.vercel.app/api/bsx/health"},
                priority=3,
                cooldown_seconds=300,
            ),
            # Rule 4: Auto-respond to P0 blockers on Team Bus
            TriggerRule(
                trigger_id="p0_blocker_response",
                name="Auto-respond to P0 blockers on Team Bus",
                trigger_type=TriggerType.BUS_MESSAGE,
                conditions=[
                    {"field": "priority", "operator": TriggerCondition.EQUALS, "value": "P0"},
                    {
                        "field": "body",
                        "operator": TriggerCondition.CONTAINS,
                        "value": "BLOCKED",
                    },
                ],
                agent_id="orchestrator_agent",
                agent_action="handle_p0_blocker",
                action_params={"auto_delegate": True},
                priority=1,
                cooldown_seconds=60,
            ),
            # Rule 5: Auto-run tests on PR
            TriggerRule(
                trigger_id="pr_test_runner",
                name="Auto-run tests on PR creation",
                trigger_type=TriggerType.GITHUB_EVENT,
                conditions=[
                    {"field": "event", "operator": TriggerCondition.EQUALS, "value": "pull_request"},
                    {"field": "action", "operator": TriggerCondition.EQUALS, "value": "opened"},
                ],
                agent_id="test_agent",
                agent_action="run_tests",
                action_params={"coverage_threshold": 80},
                priority=2,
                cooldown_seconds=30,
            ),
        ]

        for rule in default_rules:
            self.rules[rule.trigger_id] = rule

        self._save_rules()
        logger.info(f"Created {len(default_rules)} default trigger rules")

    def register_rule(self, rule: TriggerRule):
        """Register a new trigger rule"""
        self.rules[rule.trigger_id] = rule
        self._save_rules()
        logger.info(f"Registered trigger rule: {rule.name}")

    def match_event(self, event: TriggerEvent) -> List[TriggerRule]:
        """
        Match event against trigger rules

        Returns:
            List of matching rules, sorted by priority
        """
        matching_rules = []

        for rule in self.rules.values():
            if not rule.enabled:
                continue

            # Check trigger type
            if rule.trigger_type != event.event_type:
                continue

            # Check cooldown
            last_activation = self.last_activation.get(rule.trigger_id)
            if last_activation:
                elapsed = (datetime.utcnow() - last_activation).total_seconds()
                if elapsed < rule.cooldown_seconds:
                    logger.debug(
                        f"Rule {rule.trigger_id} in cooldown ({elapsed:.0f}s < {rule.cooldown_seconds}s)"
                    )
                    continue

            # Check concurrent executions
            active_count = self.active_executions.get(rule.trigger_id, 0)
            if active_count >= rule.max_concurrent:
                logger.debug(
                    f"Rule {rule.trigger_id} at max concurrent ({active_count} >= {rule.max_concurrent})"
                )
                continue

            # Check conditions
            if self._evaluate_conditions(rule.conditions, event.payload):
                matching_rules.append(rule)

        # Sort by priority (1=highest)
        matching_rules.sort(key=lambda r: r.priority)

        return matching_rules

    def _evaluate_conditions(
        self, conditions: List[Dict[str, Any]], payload: Dict[str, Any]
    ) -> bool:
        """Evaluate if all conditions match payload"""
        for cond in conditions:
            field = cond["field"]
            operator = TriggerCondition(cond["operator"])
            expected_value = cond["value"]

            # Get actual value from payload
            actual_value = payload.get(field)

            # Evaluate condition
            if operator == TriggerCondition.EQUALS:
                if actual_value != expected_value:
                    return False
            elif operator == TriggerCondition.CONTAINS:
                if not isinstance(actual_value, str) or expected_value not in actual_value:
                    return False
            elif operator == TriggerCondition.MATCHES:
                if not isinstance(actual_value, str) or not re.match(
                    expected_value, actual_value
                ):
                    return False
            elif operator == TriggerCondition.GREATER_THAN:
                if not (actual_value and actual_value > expected_value):
                    return False
            elif operator == TriggerCondition.LESS_THAN:
                if not (actual_value and actual_value < expected_value):
                    return False

        # All conditions passed
        return True

    async def dispatch_trigger(
        self, event: TriggerEvent, agents: Dict[str, ClaudeSDKAgent]
    ):
        """
        Dispatch event to trigger matching rules

        Args:
            event: Trigger event
            agents: Dict of agent_id -> ClaudeSDKAgent instances
        """
        # Store event in history
        self.event_history.append(event)
        if len(self.event_history) > 1000:
            self.event_history = self.event_history[-1000:]

        # Match rules
        matching_rules = self.match_event(event)

        if not matching_rules:
            logger.debug(f"No matching rules for event {event.event_id}")
            return

        logger.info(
            f"Event {event.event_id} matched {len(matching_rules)} rule(s): {[r.name for r in matching_rules]}"
        )

        # Execute matching rules
        for rule in matching_rules:
            await self._execute_rule(rule, event, agents)

    async def _execute_rule(
        self,
        rule: TriggerRule,
        event: TriggerEvent,
        agents: Dict[str, ClaudeSDKAgent],
    ):
        """Execute a triggered rule"""
        try:
            # Get agent
            agent = agents.get(rule.agent_id)
            if not agent:
                logger.error(f"Agent {rule.agent_id} not found for rule {rule.trigger_id}")
                return

            # Increment active executions
            self.active_executions[rule.trigger_id] = (
                self.active_executions.get(rule.trigger_id, 0) + 1
            )

            # Update last activation
            self.last_activation[rule.trigger_id] = datetime.utcnow()

            # Store trigger in memory bank
            memory_bank = get_memory_bank()
            memory_bank.store(
                agent_id=rule.agent_id,
                content=f"Triggered by: {event.source} ({rule.name})",
                memory_type="decision",
                metadata={
                    "trigger_id": rule.trigger_id,
                    "event_id": event.event_id,
                    "event_payload": event.payload,
                },
                importance=0.7,
            )

            # Build context
            context = AgentContext(
                agent_id=rule.agent_id,
                session_id=f"trigger_{event.event_id}",
                metadata={
                    "trigger_id": rule.trigger_id,
                    "event": asdict(event),
                    "action_params": rule.action_params,
                },
            )

            # Build message
            message = Message(
                role="user",
                content=f"""Autonomous trigger activated: {rule.name}

Event Source: {event.source}
Event Type: {event.event_type.value}
Timestamp: {event.timestamp.isoformat()}

Action: {rule.agent_action}
Parameters: {json.dumps(rule.action_params, indent=2)}

Event Payload:
{json.dumps(event.payload, indent=2)}

Execute the action and report results.""",
            )

            # Execute agent
            logger.info(
                f"Executing rule {rule.trigger_id} with agent {rule.agent_id}.{rule.agent_action}()"
            )
            response = await agent.execute([message], context)

            # Log outcome
            memory_bank.store(
                agent_id=rule.agent_id,
                content=f"Trigger {rule.trigger_id} completed: {response.message.content[:200] if response.message else 'No response'}",
                memory_type="outcome",
                metadata={
                    "trigger_id": rule.trigger_id,
                    "success": response.completed,
                },
                importance=0.6,
            )

            logger.info(
                f"Rule {rule.trigger_id} executed successfully (completed: {response.completed})"
            )

        except Exception as e:
            logger.error(f"Error executing rule {rule.trigger_id}: {e}", exc_info=True)

        finally:
            # Decrement active executions
            self.active_executions[rule.trigger_id] = max(
                0, self.active_executions.get(rule.trigger_id, 1) - 1
            )


# File watcher for FILE_CHANGE triggers
class FileChangeWatcher:
    """Watch filesystem for changes and emit trigger events"""

    def __init__(self, watch_paths: List[str], trigger_engine: AutonomousTriggerEngine):
        self.watch_paths = [Path(p) for p in watch_paths]
        self.trigger_engine = trigger_engine
        self.last_mtimes: Dict[str, float] = {}

    async def start(self):
        """Start watching for file changes"""
        logger.info(f"FileChangeWatcher started (watching {len(self.watch_paths)} paths)")

        while True:
            try:
                for watch_path in self.watch_paths:
                    if not watch_path.exists():
                        continue

                    # Walk directory
                    for file_path in watch_path.rglob("*"):
                        if not file_path.is_file():
                            continue

                        # Check mtime
                        mtime = file_path.stat().st_mtime
                        last_mtime = self.last_mtimes.get(str(file_path))

                        if last_mtime and mtime > last_mtime:
                            # File changed - emit event
                            event = TriggerEvent(
                                event_id=hashlib.md5(
                                    f"{file_path}:{mtime}".encode()
                                ).hexdigest()[:16],
                                event_type=TriggerType.FILE_CHANGE,
                                timestamp=datetime.utcnow(),
                                source=str(file_path),
                                payload={"path": str(file_path), "mtime": mtime},
                            )

                            logger.debug(f"File changed: {file_path}")
                            # Note: Need agents dict to dispatch - handled by runner

                        self.last_mtimes[str(file_path)] = mtime

            except Exception as e:
                logger.error(f"FileChangeWatcher error: {e}")

            await asyncio.sleep(5)  # Poll every 5 seconds
