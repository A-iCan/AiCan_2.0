"""
Atlas Reasoning Engine Implementation (Salesforce Agentforce Pattern)

Hybrid reasoning combining:
- Deterministic workflows (business rules, compliance)
- LLM-based decision making (flexibility, adaptability)
- Validation and fallback mechanisms

Based on Salesforce Atlas Reasoning Engine architecture (2025)
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Protocol

logger = logging.getLogger(__name__)


class ReasoningMode(Enum):
    """Reasoning execution modes"""
    DETERMINISTIC = "deterministic"  # Follow predefined workflow
    LLM_GUIDED = "llm_guided"  # LLM decides next action
    HYBRID = "hybrid"  # Deterministic + LLM validation
    FALLBACK = "fallback"  # Safe default action


class ActionType(Enum):
    """Types of actions the reasoning engine can take"""
    EXECUTE_WORKFLOW = "execute_workflow"
    CALL_AGENT = "call_agent"
    INVOKE_TOOL = "invoke_tool"
    REQUEST_HUMAN = "request_human"
    FALLBACK = "fallback"


@dataclass
class Task:
    """Task to be reasoned about"""
    task_id: str
    description: str
    context: Dict[str, Any]
    constraints: List[str]
    priority: str = "normal"
    metadata: Dict[str, Any] = None


@dataclass
class ReasoningResult:
    """Result of reasoning process"""
    task_id: str
    action_type: ActionType
    action_payload: Dict[str, Any]
    reasoning_mode: ReasoningMode
    confidence: float
    explanation: str
    timestamp: datetime
    metadata: Dict[str, Any]


@dataclass
class BusinessRule:
    """Deterministic business rule"""
    rule_id: str
    name: str
    condition: Callable[[Task], bool]
    action: Callable[[Task], ReasoningResult]
    priority: int = 0
    description: str = ""


class ComplianceValidator(Protocol):
    """Protocol for compliance validation"""
    def validate(self, action: ReasoningResult) -> tuple[bool, str]:
        """Validate if action complies with policies"""
        ...


class LLMReasoner(Protocol):
    """Protocol for LLM-based reasoning"""
    async def decide(self, task: Task, available_actions: List[str]) -> str:
        """Decide on action using LLM"""
        ...


class AtlasReasoningEngine:
    """
    Hybrid Reasoning Engine (Salesforce Atlas Pattern)

    Combines deterministic workflows with LLM-based decision making:
    1. Check if task matches deterministic rules → Execute workflow
    2. If no deterministic path → Use LLM to reason
    3. Validate LLM decision against compliance rules
    4. Fallback to safe action if validation fails
    """

    def __init__(
        self,
        llm_reasoner: Optional[LLMReasoner] = None,
        compliance_validator: Optional[ComplianceValidator] = None,
        enable_llm_fallback: bool = True,
    ):
        """
        Initialize Atlas Reasoning Engine.

        Args:
            llm_reasoner: LLM-based reasoning component
            compliance_validator: Compliance validation component
            enable_llm_fallback: Allow LLM reasoning if no deterministic path found
        """
        self.llm_reasoner = llm_reasoner
        self.compliance_validator = compliance_validator
        self.enable_llm_fallback = enable_llm_fallback

        # Deterministic business rules (priority sorted)
        self.business_rules: List[BusinessRule] = []

        # Workflow registry
        self.workflows: Dict[str, Callable] = {}

        logger.info(
            f"Atlas Reasoning Engine initialized: "
            f"llm_fallback={enable_llm_fallback}, "
            f"rules={len(self.business_rules)}"
        )

    def register_business_rule(self, rule: BusinessRule):
        """Register a deterministic business rule"""
        self.business_rules.append(rule)
        # Sort by priority (highest first)
        self.business_rules.sort(key=lambda r: r.priority, reverse=True)
        logger.info(f"Registered business rule: {rule.name} (priority={rule.priority})")

    def register_workflow(self, workflow_id: str, workflow_func: Callable):
        """Register a deterministic workflow"""
        self.workflows[workflow_id] = workflow_func
        logger.info(f"Registered workflow: {workflow_id}")

    async def execute(self, task: Task) -> ReasoningResult:
        """
        Execute reasoning for a task.

        Flow:
        1. Check deterministic rules → Execute if match
        2. Check for registered workflow → Execute if exists
        3. Use LLM reasoning (if enabled) → Validate → Execute
        4. Fallback to safe action if all else fails

        Args:
            task: Task to reason about

        Returns:
            ReasoningResult with action and explanation
        """
        logger.info(f"Reasoning about task: {task.task_id} - {task.description}")

        # STEP 1: Check deterministic business rules
        deterministic_result = self._check_business_rules(task)
        if deterministic_result:
            logger.info(
                f"Task {task.task_id} matched deterministic rule: "
                f"{deterministic_result.explanation}"
            )
            return deterministic_result

        # STEP 2: Check for registered workflow
        workflow_result = self._check_workflows(task)
        if workflow_result:
            logger.info(f"Task {task.task_id} matched workflow: {workflow_result.explanation}")
            return workflow_result

        # STEP 3: LLM-based reasoning (if enabled)
        if self.enable_llm_fallback and self.llm_reasoner:
            llm_result = await self._llm_reasoning(task)

            # Validate LLM decision against compliance
            if self.compliance_validator:
                is_compliant, reason = self.compliance_validator.validate(llm_result)
                if not is_compliant:
                    logger.warning(
                        f"LLM decision failed compliance: {reason}. "
                        f"Falling back to safe action."
                    )
                    return self._fallback_action(task, reason)

            logger.info(f"Task {task.task_id} resolved via LLM reasoning")
            return llm_result

        # STEP 4: Fallback to safe action
        logger.warning(f"Task {task.task_id} has no deterministic path and LLM disabled. Fallback.")
        return self._fallback_action(task, "No reasoning path available")

    def _check_business_rules(self, task: Task) -> Optional[ReasoningResult]:
        """Check if task matches any deterministic business rules"""
        for rule in self.business_rules:
            try:
                if rule.condition(task):
                    logger.debug(f"Task {task.task_id} matched rule: {rule.name}")
                    return rule.action(task)
            except Exception as e:
                logger.error(f"Error evaluating rule {rule.name}: {e}")
                continue

        return None

    def _check_workflows(self, task: Task) -> Optional[ReasoningResult]:
        """Check if task matches a registered workflow"""
        # Extract workflow hint from task context
        workflow_id = task.context.get("workflow_id")
        if workflow_id and workflow_id in self.workflows:
            logger.debug(f"Task {task.task_id} matched workflow: {workflow_id}")

            # Execute workflow
            workflow_func = self.workflows[workflow_id]
            try:
                result = workflow_func(task)
                return ReasoningResult(
                    task_id=task.task_id,
                    action_type=ActionType.EXECUTE_WORKFLOW,
                    action_payload={"workflow_id": workflow_id, "result": result},
                    reasoning_mode=ReasoningMode.DETERMINISTIC,
                    confidence=1.0,
                    explanation=f"Executed deterministic workflow: {workflow_id}",
                    timestamp=datetime.now(),
                    metadata={"workflow_id": workflow_id}
                )
            except Exception as e:
                logger.error(f"Workflow {workflow_id} failed: {e}")
                return None

        return None

    async def _llm_reasoning(self, task: Task) -> ReasoningResult:
        """Use LLM to reason about task"""
        logger.debug(f"Using LLM reasoning for task: {task.task_id}")

        # Get available actions
        available_actions = [
            "execute_workflow",
            "call_agent",
            "invoke_tool",
            "request_human",
        ]

        # Ask LLM to decide
        decision = await self.llm_reasoner.decide(task, available_actions)

        # Parse LLM decision (simplified - in production, use structured output)
        action_type = self._parse_action_type(decision)

        return ReasoningResult(
            task_id=task.task_id,
            action_type=action_type,
            action_payload={"decision": decision},
            reasoning_mode=ReasoningMode.LLM_GUIDED,
            confidence=0.75,  # LLM confidence (in production, get from model)
            explanation=f"LLM decided: {decision}",
            timestamp=datetime.now(),
            metadata={"llm_decision": decision}
        )

    def _fallback_action(self, task: Task, reason: str) -> ReasoningResult:
        """Generate safe fallback action"""
        logger.info(f"Generating fallback action for task {task.task_id}: {reason}")

        return ReasoningResult(
            task_id=task.task_id,
            action_type=ActionType.REQUEST_HUMAN,
            action_payload={
                "message": f"Unable to automatically process task: {task.description}",
                "reason": reason,
            },
            reasoning_mode=ReasoningMode.FALLBACK,
            confidence=1.0,  # Certain about needing human
            explanation=f"Fallback: {reason}. Requesting human assistance.",
            timestamp=datetime.now(),
            metadata={"fallback_reason": reason}
        )

    def _parse_action_type(self, decision: str) -> ActionType:
        """Parse action type from LLM decision"""
        decision_lower = decision.lower()

        if "workflow" in decision_lower:
            return ActionType.EXECUTE_WORKFLOW
        elif "agent" in decision_lower:
            return ActionType.CALL_AGENT
        elif "tool" in decision_lower:
            return ActionType.INVOKE_TOOL
        elif "human" in decision_lower:
            return ActionType.REQUEST_HUMAN
        else:
            return ActionType.FALLBACK


# Example: GDPR Compliance Validator
class GDPRComplianceValidator:
    """Validate actions comply with GDPR"""

    def __init__(self):
        self.restricted_actions = [
            "delete_user_data_without_consent",
            "share_data_with_third_party",
            "process_data_without_legal_basis",
        ]

    def validate(self, action: ReasoningResult) -> tuple[bool, str]:
        """Validate if action complies with GDPR"""
        action_str = str(action.action_payload).lower()

        for restricted in self.restricted_actions:
            if restricted.replace("_", " ") in action_str:
                return False, f"GDPR violation: {restricted}"

        # Check for data minimization principle
        if "collect" in action_str and "all" in action_str:
            return False, "GDPR violation: data minimization principle"

        return True, "GDPR compliant"


# Example: Simple LLM Reasoner (stub for production integration)
class SimpleLLMReasoner:
    """Simple LLM reasoner (replace with actual LLM in production)"""

    async def decide(self, task: Task, available_actions: List[str]) -> str:
        """Decide on action using LLM"""
        # In production, call actual LLM (Anthropic, OpenAI, etc.)
        # For now, return deterministic decision based on task description

        task_lower = task.description.lower()

        if "urgent" in task_lower or "critical" in task_lower:
            return "request_human: Task requires immediate human attention"
        elif "analyze" in task_lower or "research" in task_lower:
            return "call_agent: research_agent"
        elif "code" in task_lower or "implement" in task_lower:
            return "call_agent: code_agent"
        else:
            return "invoke_tool: general_processor"


# Production-ready factory
def create_atlas_engine(
    environment: str = "production",
    llm_model: str = "claude-sonnet-4",
) -> AtlasReasoningEngine:
    """
    Factory function to create Atlas Reasoning Engine.

    Args:
        environment: "production", "staging", "development"
        llm_model: LLM model to use for reasoning

    Returns:
        Configured AtlasReasoningEngine instance
    """
    env = environment.lower()

    # Initialize LLM reasoner
    llm_reasoner = SimpleLLMReasoner()  # Replace with actual LLM

    # Initialize compliance validator
    compliance_validator = GDPRComplianceValidator()

    # Create engine
    engine = AtlasReasoningEngine(
        llm_reasoner=llm_reasoner,
        compliance_validator=compliance_validator,
        enable_llm_fallback=(env != "production"),  # Disable LLM fallback in prod for safety
    )

    # Register common business rules
    _register_common_rules(engine)

    return engine


def _register_common_rules(engine: AtlasReasoningEngine):
    """Register common business rules"""

    # Rule 1: High-priority tasks go to human immediately
    engine.register_business_rule(BusinessRule(
        rule_id="high_priority_human",
        name="High Priority → Human",
        condition=lambda task: task.priority == "critical",
        action=lambda task: ReasoningResult(
            task_id=task.task_id,
            action_type=ActionType.REQUEST_HUMAN,
            action_payload={"reason": "Critical priority task"},
            reasoning_mode=ReasoningMode.DETERMINISTIC,
            confidence=1.0,
            explanation="Critical priority tasks require human oversight",
            timestamp=datetime.now(),
            metadata={"rule": "high_priority_human"}
        ),
        priority=100,
        description="Route critical priority tasks to human immediately"
    ))

    # Rule 2: Compliance-sensitive tasks use deterministic workflow
    engine.register_business_rule(BusinessRule(
        rule_id="compliance_workflow",
        name="Compliance → Workflow",
        condition=lambda task: "compliance" in task.description.lower() or "gdpr" in task.description.lower(),
        action=lambda task: ReasoningResult(
            task_id=task.task_id,
            action_type=ActionType.EXECUTE_WORKFLOW,
            action_payload={"workflow_id": "compliance_review"},
            reasoning_mode=ReasoningMode.DETERMINISTIC,
            confidence=1.0,
            explanation="Compliance tasks use pre-approved workflow",
            timestamp=datetime.now(),
            metadata={"rule": "compliance_workflow"}
        ),
        priority=90,
        description="Route compliance-related tasks to certified workflow"
    ))

    # Rule 3: Data deletion requests require human approval
    engine.register_business_rule(BusinessRule(
        rule_id="data_deletion_human",
        name="Data Deletion → Human",
        condition=lambda task: "delete" in task.description.lower() and "data" in task.description.lower(),
        action=lambda task: ReasoningResult(
            task_id=task.task_id,
            action_type=ActionType.REQUEST_HUMAN,
            action_payload={"reason": "Data deletion requires approval"},
            reasoning_mode=ReasoningMode.DETERMINISTIC,
            confidence=1.0,
            explanation="Data deletion operations require human approval (GDPR compliance)",
            timestamp=datetime.now(),
            metadata={"rule": "data_deletion_human"}
        ),
        priority=95,
        description="Data deletion operations require explicit human approval"
    ))
