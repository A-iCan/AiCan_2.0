"""
SalesAgent: AI-Powered Sales Workflow Orchestration

This agent implements the core business logic for automated sales workflows,
including lead scoring, email drafting, and CRM integration.

Architecture: Orchestrator Pattern
Design Principles: F²S² (Fast, Safe, Simple, Scalable)
Inspired by: Salesforce Agentforce, HubSpot Sales Hub AI, Drift Conversational AI
"""

import yaml
from typing import Dict, Optional
from pathlib import Path

from agents.sales_agent.crm_connector import CRMConnector
from agents.sales_agent.lead_scorer import LeadScorer
from agents.sales_agent.email_drafter import EmailDrafter


class SalesAgent:
    """
    Orchestrates AI-powered sales workflows with decision-making guardrails.

    Core Workflow:
    1. Fetch lead data from CRM
    2. Score lead intent (ML/rule-based)
    3. Make action decision based on score threshold
    4. Draft personalized email if high-intent
    5. Log interaction back to CRM

    Guardrails:
    - Resource conservation: Only take action on high-intent leads (score > 0.7)
    - Token budget management: Avoid LLM calls for low-value leads
    - Regression prevention: Clear decision boundaries and testable logic
    """

    # Decision threshold for taking action
    ACTION_THRESHOLD = 0.7

    def __init__(self, config_path: str):
        """
        Initialize SalesAgent with configuration and component dependencies.

        Args:
            config_path: Path to YAML configuration file

        Configuration format:
            ```yaml
            pricing_data_path: data/pricing.yaml
            action_threshold: 0.7  # Optional: Override default threshold
            ```
        """
        self.config_path = config_path

        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)

        # Initialize components (dependency injection pattern)
        self.crm = CRMConnector()
        self.scorer = LeadScorer(config_path)
        self.drafter = EmailDrafter()

        # Override threshold if configured
        self.action_threshold = self.config.get('action_threshold', self.ACTION_THRESHOLD)

    def run_workflow(self, lead_id: str) -> Dict:
        """
        Execute the complete sales workflow for a given lead.

        This is the PRIMARY GUARDRAIL TEST POINT: The core orchestration logic
        that determines when to take revenue-generating action vs. conserve resources.

        Args:
            lead_id: Unique identifier for the lead in the CRM

        Returns:
            Dictionary containing workflow results:
            {
                "action": "email_drafted" | "no_action",
                "score": float,
                "details": Dict (email draft if action taken),
                "error": str (if error occurred)
            }

        Workflow Logic (CORE BUSINESS RULES):
        - IF lead not found → return error
        - IF score <= threshold → return no_action (conserve tokens)
        - IF score > threshold → draft email + log to CRM

        Test Coverage Requirements:
        - High-intent path (score > 0.7): Assert email drafted
        - Low-intent path (score <= 0.7): Assert no_action
        - Error path (lead not found): Assert error handling
        """
        # Step 1: Fetch lead data from CRM
        lead_data = self.crm.fetch_lead(lead_id)

        if lead_data is None:
            return {
                "action": "error",
                "error": "Lead not found",
                "score": 0.0
            }

        # Step 2: Score the lead's intent
        score = self.scorer.score_lead(lead_data)

        # Step 3: DECISION POINT - Core monetization logic
        if score <= self.action_threshold:
            # Low-intent: Conserve resources (no LLM call, no email draft)
            return {
                "action": "no_action",
                "score": score,
                "details": {
                    "reason": f"Score {score:.2f} below threshold {self.action_threshold}",
                    "recommendation": "Add to nurture campaign"
                }
            }

        # Step 4: High-intent path - Take action
        email_draft = self.drafter.draft_email(lead_data, score)

        # Step 5: Log interaction to CRM
        log_success = self.crm.log_interaction(
            lead_id=lead_id,
            interaction_type="email_drafted",
            details={"subject": email_draft["subject"]}
        )

        return {
            "action": "email_drafted",
            "score": score,
            "details": email_draft,
            "crm_logged": log_success
        }
