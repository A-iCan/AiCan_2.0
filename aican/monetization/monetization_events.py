"""Canonical monetization event schema + helper emitters.

This module normalizes monetization signals (offers, leads, deals) into a single
payload so OfferSlotEngine, MergeProof experiments, and CI guardrails speak the
same language. Events can optionally be published to the Team Bus via a
pluggable publisher interface, while always returning a dict suitable for file
logging or analytics ingestion.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional, Protocol

DEFAULT_MONETIZATION_CAP_PREFIX = "CAP:MERGEPROOF_MONETIZATION:"


class MonetizationEventType(str, Enum):
    LEAD_CREATED = "monetization.lead_created"
    LEAD_QUALIFIED = "monetization.lead_qualified"
    DEAL_CLOSED = "monetization.deal_closed"
    OFFER_SHOWN = "monetization.offer_shown"
    OFFER_CLICKED = "monetization.offer_clicked"
    OFFER_CONVERTED = "monetization.offer_converted"
    EXPERIMENT_PROMOTED = "monetization.experiment_promoted"


@dataclass
class MonetizationEvent:
    event_type: MonetizationEventType
    source: str
    correlation_id: Optional[str] = None
    user_id: Optional[str] = None
    account_id: Optional[str] = None
    lead_id: Optional[str] = None
    opportunity_id: Optional[str] = None
    experiment_id: Optional[str] = None
    offer_slot_id: Optional[str] = None
    offer_variant_id: Optional[str] = None
    amount: Optional[float] = None
    currency: str = "USD"
    properties: Dict[str, Any] = field(default_factory=dict)
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    )

    def to_payload(self) -> Dict[str, Any]:
        payload = {
            "event_id": self.event_id,
            "ts": self.timestamp,
            "event_type": self.event_type.value,
            "source": self.source,
            "correlation_id": self.correlation_id,
            "user_id": self.user_id,
            "account_id": self.account_id,
            "lead_id": self.lead_id,
            "opportunity_id": self.opportunity_id,
            "experiment_id": self.experiment_id,
            "offer_slot_id": self.offer_slot_id,
            "offer_variant_id": self.offer_variant_id,
            "amount": self.amount,
            "currency": self.currency,
            "properties": self.properties,
        }
        # Drop nulls for cleaner payloads
        return {k: v for k, v in payload.items() if v is not None}


class MonetizationBusPublisher(Protocol):
    def publish(self, cap: str, message: Dict[str, Any]) -> None:  # pragma: no cover - interface
        ...


default_publisher: Optional[MonetizationBusPublisher] = None


def configure_default_publisher(publisher: Optional[MonetizationBusPublisher]) -> None:
    global default_publisher
    default_publisher = publisher


def build_cap(event_type: MonetizationEventType) -> str:
    return f"{DEFAULT_MONETIZATION_CAP_PREFIX}{event_type.value}"


def publish_event(event: MonetizationEvent, *, dry_run: bool = False) -> Dict[str, Any]:
    payload = event.to_payload()
    cap = build_cap(event.event_type)
    if default_publisher and not dry_run:
        default_publisher.publish(cap, payload)
    return {"cap": cap, "payload": payload, "dry_run": dry_run}


# ---------------------------------------------------------------------------
# High-level emitters
# ---------------------------------------------------------------------------


def emit_offer_shown(**kwargs: Any) -> Dict[str, Any]:
    dry_run = kwargs.pop("dry_run", False)
    event = MonetizationEvent(
        event_type=MonetizationEventType.OFFER_SHOWN,
        source=kwargs.pop("source", "offer_slot_engine"),
        **kwargs,
    )
    return publish_event(event, dry_run=dry_run)


def emit_offer_clicked(**kwargs: Any) -> Dict[str, Any]:
    dry_run = kwargs.pop("dry_run", False)
    event = MonetizationEvent(
        event_type=MonetizationEventType.OFFER_CLICKED,
        source=kwargs.pop("source", "offer_slot_engine"),
        **kwargs,
    )
    return publish_event(event, dry_run=dry_run)


def emit_offer_converted(**kwargs: Any) -> Dict[str, Any]:
    dry_run = kwargs.pop("dry_run", False)
    event = MonetizationEvent(
        event_type=MonetizationEventType.OFFER_CONVERTED,
        source=kwargs.pop("source", "offer_slot_engine"),
        **kwargs,
    )
    return publish_event(event, dry_run=dry_run)


def emit_lead_created(**kwargs: Any) -> Dict[str, Any]:
    dry_run = kwargs.pop("dry_run", False)
    event = MonetizationEvent(
        event_type=MonetizationEventType.LEAD_CREATED,
        source=kwargs.pop("source", "mergeproof"),
        **kwargs,
    )
    return publish_event(event, dry_run=dry_run)


def emit_deal_closed(**kwargs: Any) -> Dict[str, Any]:
    dry_run = kwargs.pop("dry_run", False)
    event = MonetizationEvent(
        event_type=MonetizationEventType.DEAL_CLOSED,
        source=kwargs.pop("source", "mergeproof"),
        **kwargs,
    )
    return publish_event(event, dry_run=dry_run)


def emit_experiment_promoted(**kwargs: Any) -> Dict[str, Any]:
    dry_run = kwargs.pop("dry_run", False)
    event = MonetizationEvent(
        event_type=MonetizationEventType.EXPERIMENT_PROMOTED,
        source=kwargs.pop("source", "mergeproof"),
        **kwargs,
    )
    return publish_event(event, dry_run=dry_run)


__all__ = [
    "MonetizationEvent",
    "MonetizationEventType",
    "MonetizationBusPublisher",
    "DEFAULT_MONETIZATION_CAP_PREFIX",
    "configure_default_publisher",
    "publish_event",
    "emit_offer_shown",
    "emit_offer_clicked",
    "emit_offer_converted",
    "emit_lead_created",
    "emit_deal_closed",
    "emit_experiment_promoted",
]
