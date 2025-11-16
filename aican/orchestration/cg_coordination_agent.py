"""
CGCoordinationAgent

High-level coordinator that:
- Understands bus:v3 messages.
- Routes tasks to domain-specific agents (DevApp / Platform / DevAge).
- Is persistence-agnostic: actual agents are injected or lazily imported.
- Is safe by default: dry-run mode + ADSM-friendly design for rapid iteration.

This file intentionally avoids heavy dependencies and concrete agent imports.
Use adapter objects or lazy imports in real deployment.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, Optional, Protocol, Literal
import uuid
import datetime as dt
import logging

logger = logging.getLogger(__name__)


# ---------------------------
# Bus message & result types
# ---------------------------

Priority = Literal["P0", "P1", "P2", "P3"]

@dataclass
class BusMessageV3:
    version: str
    source: str
    target: str
    priority: Priority
    idempotency_key: str
    task_type: str
    payload: Dict[str, Any]
    pointers: Dict[str, str]  # URLs / IDs only, no raw payloads


@dataclass
class CoordinationResult:
    status: Literal["OK", "SKIPPED", "ERROR"]
    task_type: str
    message: str
    details: Dict[str, Any]


# ---------------------------
# Agent adapter protocols
# ---------------------------

class SalesAgentAdapter(Protocol):
    def score_lead(self, lead: Dict[str, Any]) -> Dict[str, Any]:
        ...


class ProductAgentAdapter(Protocol):
    def recommend_offers(self, lead: Dict[str, Any]) -> Dict[str, Any]:
        ...


class EmailAgentAdapter(Protocol):
    def send_email(self, to: str, subject: str, body: str, dry_run: bool = False) -> Dict[str, Any]:
        ...


class SocialAgentAdapter(Protocol):
    def publish(self, post: Dict[str, Any], dry_run: bool = False) -> Dict[str, Any]:
        ...


class ExperimentAgentAdapter(Protocol):
    def run_experiment(self, spec: Dict[str, Any]) -> Dict[str, Any]:
        ...


class NotebookClientAdapter(Protocol):
    def log_event(self, event: Dict[str, Any]) -> None:
        ...


# ---------------------------
# CGCoordinationAgent
# ---------------------------

class CGCoordinationAgent:
    """
    Central coordinator for AiCan Developer Platform.

    - Supports multiple domains (devapp, platform, devage).
    - Delegates to injected adapters, so we don't hard-code repo details.
    - Safe default: dry_run=True for outbound side effects (email / social).
    """

    def __init__(
        self,
        sales_agent: Optional[SalesAgentAdapter] = None,
        product_agent: Optional[ProductAgentAdapter] = None,
        email_agent: Optional[EmailAgentAdapter] = None,
        facebook_agent: Optional[SocialAgentAdapter] = None,
        instagram_agent: Optional[SocialAgentAdapter] = None,
        experiment_agent: Optional[ExperimentAgentAdapter] = None,
        notebook_client: Optional[NotebookClientAdapter] = None,
        dry_run: bool = True,
    ) -> None:
        self.sales_agent = sales_agent
        self.product_agent = product_agent
        self.email_agent = email_agent
        self.facebook_agent = facebook_agent
        self.instagram_agent = instagram_agent
        self.experiment_agent = experiment_agent
        self.notebook_client = notebook_client
        self.dry_run = dry_run

    # ---- Public entrypoint ----

    def handle_bus_message(self, msg: BusMessageV3) -> CoordinationResult:
        """Route a bus:v3 message to the correct workflow based on task_type."""
        logger.info("CGCoordinationAgent received task %s with priority %s", msg.task_type, msg.priority)
        try:
            if msg.task_type == "SOCIAL_CAMPAIGN_LAUNCH":
                return self._handle_social_campaign(msg)
            elif msg.task_type == "LEAD_NURTURE_EMAIL":
                return self._handle_lead_nurture(msg)
            elif msg.task_type == "DEVAGE_EXPERIMENT_RUN":
                return self._handle_devage_experiment(msg)
            else:
                return CoordinationResult(
                    status="SKIPPED",
                    task_type=msg.task_type,
                    message=f"Unknown task_type '{msg.task_type}', skipping.",
                    details={},
                )
        except Exception as e:
            logger.exception("Error handling bus message")
            return CoordinationResult(
                status="ERROR",
                task_type=msg.task_type,
                message=str(e),
                details={},
            )

    # ---- Workflow handlers ----

    def _handle_social_campaign(self, msg: BusMessageV3) -> CoordinationResult:
        """
        SOCIAL_CAMPAIGN_LAUNCH:
        - Expect payload with lead + product context.
        - Use ProductAgent to generate offers.
        - Use Email + FB + IG agents to broadcast.
        """
        if not (self.product_agent and self.email_agent and (self.facebook_agent or self.instagram_agent)):
            return CoordinationResult(
                status="ERROR",
                task_type=msg.task_type,
                message="Required agents (product/email/social) not wired into CGCoordinationAgent.",
                details={},
            )

        lead = msg.payload.get("lead", {})
        context = msg.payload.get("context", {})
        campaign_id = msg.payload.get("campaign_id", str(uuid.uuid4()))

        product_rec = self.product_agent.recommend_offers({"lead": lead, "context": context})
        offers = product_rec.get("offers", [])

        email_result = None
        social_results = []

        # Email
        to_addr = lead.get("email")
        if to_addr:
            subject = f"[DevApp] {product_rec.get('subject', 'New offer for you')}"
            body = product_rec.get("email_body", "See attached offers.")
            email_result = self.email_agent.send_email(to_addr, subject, body, dry_run=self.dry_run)

        # Social (fan-out)
        post_payload = {
            "campaign_id": campaign_id,
            "caption": product_rec.get("social_caption", "Check out our latest offer!"),
            "media_url": product_rec.get("social_media_url"),
            "link_url": context.get("landing_page_url"),
            "metadata": {"lead_id": lead.get("id"), "offers_count": len(offers)},
        }

        if self.facebook_agent:
            social_results.append(
                self.facebook_agent.publish(post_payload, dry_run=self.dry_run)
            )
        if self.instagram_agent:
            social_results.append(
                self.instagram_agent.publish(post_payload, dry_run=self.dry_run)
            )

        details = {
            "email_result": email_result,
            "social_results": social_results,
            "campaign_id": campaign_id,
        }

        if self.notebook_client:
            self.notebook_client.log_event(
                {
                    "ts": dt.datetime.utcnow().isoformat(),
                    "event_type": "SOCIAL_CAMPAIGN_LAUNCH",
                    "campaign_id": campaign_id,
                    "lead": lead,
                    "results": details,
                }
            )

        return CoordinationResult(
            status="OK",
            task_type=msg.task_type,
            message="Social campaign executed (dry_run=%s)" % self.dry_run,
            details=details,
        )

    def _handle_lead_nurture(self, msg: BusMessageV3) -> CoordinationResult:
        """
        LEAD_NURTURE_EMAIL:
        - Use SalesAgent to (optionally) rescore.
        - Use ProductAgent to pick a single best follow-up offer.
        - EmailAgent sends nurturing email.
        """
        if not (self.sales_agent and self.product_agent and self.email_agent):
            return CoordinationResult(
                status="ERROR",
                task_type=msg.task_type,
                message="Required agents (sales/product/email) not wired.",
                details={},
            )

        lead = msg.payload.get("lead", {})
        context = msg.payload.get("context", {})
        lead_score = self.sales_agent.score_lead(lead)
        product_rec = self.product_agent.recommend_offers({"lead": lead, "context": context, "score": lead_score})

        to_addr = lead.get("email")
        if not to_addr:
            return CoordinationResult(
                status="ERROR",
                task_type=msg.task_type,
                message="Lead has no email; cannot send nurture sequence.",
                details={"lead": lead},
            )

        subject = product_rec.get("subject", "Quick update for you")
        body = product_rec.get("email_body", "Just checking in. We thought you might like this.")
        email_result = self.email_agent.send_email(to_addr, subject, body, dry_run=self.dry_run)

        if self.notebook_client:
            self.notebook_client.log_event(
                {
                    "ts": dt.datetime.utcnow().isoformat(),
                    "event_type": "LEAD_NURTURE_EMAIL",
                    "lead": lead,
                    "lead_score": lead_score,
                    "result": email_result,
                }
            )

        return CoordinationResult(
            status="OK",
            task_type=msg.task_type,
            message="Lead nurture email sent (dry_run=%s)" % self.dry_run,
            details={"email_result": email_result},
        )

    def _handle_devage_experiment(self, msg: BusMessageV3) -> CoordinationResult:
        """
        DEVAGE_EXPERIMENT_RUN:
        - Delegates to DevAge Experiment Agent.
        - Logs outcome to Scientific Notebook for meta-learning.
        """
        if not (self.experiment_agent and self.notebook_client):
            return CoordinationResult(
                status="ERROR",
                task_type=msg.task_type,
                message="DevAge experiment_agent or notebook_client not wired.",
                details={},
            )

        spec = msg.payload.get("experiment_spec", {})
        result = self.experiment_agent.run_experiment(spec)

        self.notebook_client.log_event(
            {
                "ts": dt.datetime.utcnow().isoformat(),
                "event_type": "DEVAGE_EXPERIMENT_RUN",
                "spec": spec,
                "result": result,
            }
        )

        return CoordinationResult(
            status="OK",
            task_type=msg.task_type,
            message="DevAge experiment executed and logged.",
            details={"result": result},
        )


# ---------------------------
# Helper: construct BusMessageV3 from raw dict
# ---------------------------

def bus_message_from_dict(data: Dict[str, Any]) -> BusMessageV3:
    return BusMessageV3(
        version=data.get("version", "v3"),
        source=data["source"],
        target=data["target"],
        priority=data.get("priority", "P2"),
        idempotency_key=data.get("idempotency_key", str(uuid.uuid4())),
        task_type=data["task_type"],
        payload=data.get("payload", {}),
        pointers=data.get("pointers", {}),
    )
