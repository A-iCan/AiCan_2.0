#!/usr/bin/env python3
"""
Outreach Automation Agent for DevApp.

Sends warm LinkedIn DMs and email sequences to qualified leads.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path
import json

from aican.agents.base import BaseAgent, AgentContext, AgentResponse, Message

logger = logging.getLogger(__name__)


class OutreachAutomationAgent(BaseAgent):
    """Agent that automates outreach via LinkedIn DMs and email sequences."""

    def __init__(self):
        super().__init__(
            agent_id="devapp_outreach_automation_agent",
            name="Outreach Automation Agent",
            description="Automates warm outreach via LinkedIn DMs and email sequences for DevApp leads",
            capabilities=["linkedin_api", "email_api", "sequence_management"],
        )
        self.leads_dir = Path("DevApp/leads")
        self.outreach_dir = Path("DevApp/outreach")
        self.leads_dir.mkdir(parents=True, exist_ok=True)
        self.outreach_dir.mkdir(parents=True, exist_ok=True)

    async def execute(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> AgentResponse:
        """Execute outreach automation for qualified leads."""
        logger.info(f"OutreachAutomationAgent executing for context: {context.agent_id}")

        try:
            # Load qualified leads
            leads = self._load_qualified_leads()

            if not leads:
                logger.warning("No qualified leads found for outreach")
                return AgentResponse(
                    message=Message(
                        content="No qualified leads found. Run lead generation agents first.",
                        role="assistant",
                    ),
                    completed=False,
                    metadata={"error": "no_leads"},
                )

            # Process first 10 leads (configurable)
            leads_to_contact = leads[:10]
            
            # Send LinkedIn DMs (mock - replace with actual LinkedIn API)
            linkedin_results = await self._send_linkedin_dms(leads_to_contact[:5])

            # Send email sequence (mock - replace with actual email API)
            email_results = await self._send_email_sequence(leads_to_contact[5:])

            # Combine results
            total_contacted = len(linkedin_results) + len(email_results)
            successful = sum(1 for r in linkedin_results + email_results if r.get("status") == "sent")

            # Save outreach log
            outreach_log = self.outreach_dir / f"outreach_log_{datetime.now().strftime('%Y%m%d')}.json"
            self._save_outreach_log(
                {
                    "timestamp": datetime.now().isoformat(),
                    "linkedin_dms": linkedin_results,
                    "emails": email_results,
                    "total_contacted": total_contacted,
                    "successful": successful,
                },
                outreach_log,
            )

            logger.info(f"Contacted {total_contacted} leads ({successful} successful)")

            return AgentResponse(
                message=Message(
                    content=f"Outreach completed: {successful}/{total_contacted} messages sent. Logged to {outreach_log}",
                    role="assistant",
                ),
                completed=True,
                metadata={
                    "total_contacted": total_contacted,
                    "successful": successful,
                    "linkedin_count": len(linkedin_results),
                    "email_count": len(email_results),
                    "log_file": str(outreach_log),
                },
            )

        except Exception as e:
            logger.error(f"OutreachAutomationAgent execution failed: {e}", exc_info=True)
            return AgentResponse(
                message=Message(
                    content=f"Outreach failed: {str(e)}",
                    role="assistant",
                ),
                completed=False,
                metadata={"error": str(e)},
            )

    def _load_qualified_leads(self) -> List[Dict]:
        """Load qualified leads from all lead files."""
        leads = []
        for lead_file in self.leads_dir.glob("*_leads_*.json"):
            try:
                data = json.loads(lead_file.read_text())
                if isinstance(data, list):
                    # Filter for qualified leads (score >= 0.6)
                    qualified = [lead for lead in data if lead.get("qualification_score", 0) >= 0.6]
                    leads.extend(qualified)
            except Exception as e:
                logger.warning(f"Failed to load leads from {lead_file}: {e}")

        # Deduplicate by email/contact
        seen = set()
        unique_leads = []
        for lead in leads:
            email = lead.get("contact_email") or lead.get("email")
            if email and email not in seen:
                seen.add(email)
                unique_leads.append(lead)

        return unique_leads

    async def _send_linkedin_dms(self, leads: List[Dict]) -> List[Dict]:
        """Send LinkedIn DMs to leads (mock - replace with actual LinkedIn API)."""
        # TODO: Replace with actual LinkedIn API integration
        # LinkedIn API: https://www.linkedin.com/developers/apps
        results = []
        for lead in leads:
            await asyncio.sleep(0.1)  # Simulate API call
            results.append({
                "lead_email": lead.get("contact_email"),
                "lead_name": lead.get("name"),
                "platform": "linkedin",
                "status": "sent",
                "timestamp": datetime.now().isoformat(),
                "message_template": "warm_intro_devapp",
            })
        return results

    async def _send_email_sequence(self, leads: List[Dict]) -> List[Dict]:
        """Send email sequence to leads (mock - replace with actual email API)."""
        # TODO: Replace with actual email API integration (Gmail API, SendGrid, etc.)
        # Use existing scripts/send_email_batch.py as reference
        results = []
        for lead in leads:
            await asyncio.sleep(0.1)  # Simulate API call
            results.append({
                "lead_email": lead.get("contact_email"),
                "lead_name": lead.get("name"),
                "platform": "email",
                "status": "sent",
                "sequence": "email_1",
                "timestamp": datetime.now().isoformat(),
            })
        return results

    def _save_outreach_log(self, log_data: Dict, filepath: Path):
        """Save outreach log to JSON file."""
        filepath.write_text(json.dumps(log_data, indent=2, default=str))

