#!/usr/bin/env python3
"""
Subagent Configuration - All Use Haiku

User Directive: "subagents should all use haiku"
Date: 2025-11-05
Compliance: SOP v24.1

All subagents now use Claude 3.5 Haiku for:
- Speed: Fastest Claude model
- Cost: Most cost-effective ($1/MTok in, $5/MTok out)
- Efficiency: Sufficient for structured daemon tasks

Model: claude-3-5-haiku-20241022
"""

# Default model for ALL subagents
SUBAGENT_MODEL = "claude-3-5-haiku-20241022"

# Subagent model assignments (all Haiku per user directive)
SUBAGENT_MODELS = {
    "pr_creator_jwt": SUBAGENT_MODEL,
    "dsm_audit_coordinator": SUBAGENT_MODEL,
    "gumroad_sale_listener": SUBAGENT_MODEL,
    "deployment_agent": SUBAGENT_MODEL,
    "autonomous_code_improver": SUBAGENT_MODEL,
    "code_coordinator": SUBAGENT_MODEL,
}

# Why Haiku for all subagents:
# - User directive (simplified architecture)
# - Fast response times (1-3 seconds)
# - Cost-effective for high-frequency operations
# - Sufficient reasoning for structured tasks
# - Consistent behavior across all agents

def get_subagent_model(agent_name: str) -> str:
    """Get model for subagent (all use Haiku)."""
    return SUBAGENT_MODELS.get(agent_name, SUBAGENT_MODEL)

