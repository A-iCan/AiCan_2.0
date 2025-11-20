#!/usr/bin/env python3
"""
Demo Scheduling Agent for DevApp.

Integrates with Calendly to auto-qualify leads and schedule demos.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path
import json

from aican.agents.base import BaseAgent, AgentContext, AgentResponse, Message

logger = logging.getLogger(__name__)


class DemoSchedulingAgent(BaseAgent):
    """Agent that auto-qualifies leads and schedules demos via Calendly."""

    def __init__(self):
        super().__init__(
            agent_id="devapp_demo_scheduling_agent",
            name="Demo Scheduling Agent",
            description="Auto-qualifies leads and schedules demos via Calendly integration for DevApp",
            capabilities=["calendly_api", "lead_qualification", "demo_scheduling"],
        )
        self.leads_dir = Path("DevApp/leads")
        self.demos_dir = Path("DevApp/demos")
        self.leads_dir.mkdir(parents=True, exist_ok=True)
        self.demos_dir.mkdir(parents=True, exist_ok=True)

    async def execute(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> AgentResponse:
        """Execute demo scheduling for qualified leads."""
        logger.info(f"DemoSchedulingAgent executing for context: {context.agent_id}")

        try:
            # Load qualified leads from outreach
            leads = self._load_qualified_leads()

            if not leads:
                logger.warning("No qualified leads found for demo scheduling")
                return AgentResponse(
                    message=Message(
                        content="No qualified leads found. Run outreach agent first.",
                        role="assistant",
                    ),
                    completed=False,
                    metadata={"error": "no_leads"},
                )

            # Auto-qualify leads (check response rates, engagement)
            qualified_for_demo = await self._auto_qualify_leads(leads)

            # Schedule demos via Calendly (mock - replace with actual Calendly API)
            scheduled_demos = await self._schedule_calendly_demos(qualified_for_demo)

            # Save demo schedule
            demo_schedule_file = self.demos_dir / f"demo_schedule_{datetime.now().strftime('%Y%m%d')}.json"
            self._save_demo_schedule(
                {
                    "timestamp": datetime.now().isoformat(),
                    "total_leads": len(leads),
                    "qualified": len(qualified_for_demo),
                    "scheduled": len(scheduled_demos),
                    "demos": scheduled_demos,
                },
                demo_schedule_file,
            )

            logger.info(f"Scheduled {len(scheduled_demos)} demos from {len(qualified_for_demo)} qualified leads")

            return AgentResponse(
                message=Message(
                    content=f"Demo scheduling completed: {len(scheduled_demos)} demos scheduled. Saved to {demo_schedule_file}",
                    role="assistant",
                ),
                completed=True,
                metadata={
                    "total_leads": len(leads),
                    "qualified": len(qualified_for_demo),
                    "scheduled": len(scheduled_demos),
                    "schedule_file": str(demo_schedule_file),
                },
            )

        except Exception as e:
            logger.error(f"DemoSchedulingAgent execution failed: {e}", exc_info=True)
            return AgentResponse(
                message=Message(
                    content=f"Demo scheduling failed: {str(e)}",
                    role="assistant",
                ),
                completed=False,
                metadata={"error": str(e)},
            )

    def _load_qualified_leads(self) -> List[Dict]:
        """Load qualified leads from outreach logs."""
        leads = []
        outreach_dir = Path("DevApp/outreach")
        if not outreach_dir.exists():
            return leads

        for log_file in outreach_dir.glob("outreach_log_*.json"):
            try:
                data = json.loads(log_file.read_text())
                # Extract leads from LinkedIn DMs and emails
                for result in data.get("linkedin_dms", []) + data.get("emails", []):
                    if result.get("status") == "sent":
                        leads.append({
                            "contact_email": result.get("lead_email"),
                            "name": result.get("lead_name"),
                            "platform": result.get("platform"),
                            "contacted_at": result.get("timestamp"),
                        })
            except Exception as e:
                logger.warning(f"Failed to load outreach log from {log_file}: {e}")

        return leads

    async def _auto_qualify_leads(self, leads: List[Dict]) -> List[Dict]:
        """Auto-qualify leads based on engagement and response rates."""
        qualified = []
        for lead in leads:
            # Qualification criteria:
            # - Responded to outreach
            # - Opened email (tracked via email service)
            # - Clicked link
            # - High qualification score
            
            # Mock: Check if lead responded (replace with actual engagement tracking)
            has_responded = await self._check_lead_response(lead)
            
            if has_responded:
                lead["qualified_for_demo"] = True
                lead["qualification_reason"] = "Responded to outreach"
                qualified.append(lead)
            elif lead.get("qualification_score", 0) >= 0.8:
                lead["qualified_for_demo"] = True
                lead["qualification_reason"] = "High qualification score"
                qualified.append(lead)

        return qualified

    async def _check_lead_response(self, lead: Dict) -> bool:
        """Check if lead responded to outreach (mock - replace with actual tracking)."""
        # TODO: Replace with actual email tracking API or CRM integration
        await asyncio.sleep(0.05)  # Simulate API call
        # Mock: 30% response rate
        return hash(lead.get("contact_email", "")) % 10 < 3

    async def _schedule_calendly_demos(self, leads: List[Dict]) -> List[Dict]:
        """Schedule demos via Calendly API (mock - replace with actual Calendly API)."""
        # TODO: Replace with actual Calendly API integration
        # Calendly API: https://developer.calendly.com/api-docs
        demos = []
        for lead in leads[:5]:  # Process first 5 for efficiency
            await asyncio.sleep(0.1)  # Simulate API call
            demos.append({
                "lead_email": lead.get("contact_email"),
                "lead_name": lead.get("name"),
                "demo_scheduled": True,
                "calendly_event_id": f"evt_{hash(lead.get('contact_email', ''))}",
                "scheduled_at": (datetime.now().timestamp() + 86400),  # Tomorrow
                "demo_link": f"https://calendly.com/devapp-demo/{lead.get('contact_email', '').replace('@', '_')}",
                "status": "confirmed",
            })
        return demos

    def _save_demo_schedule(self, schedule_data: Dict, filepath: Path):
        """Save demo schedule to JSON file."""
        filepath.write_text(json.dumps(schedule_data, indent=2, default=str))

