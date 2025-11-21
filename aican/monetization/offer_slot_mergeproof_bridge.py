"""Bridge between OfferSlotEngine runtime events and MergeProof experiments.

This module logs every offer impression/click/conversion as canonical
MonetizationEvent payloads and also materializes summary entries that satisfy
verify_monetization_metrics.py + mergeproof_monetization_gate.py guardrails.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

from aican.monetization.monetization_events import (
    emit_offer_clicked,
    emit_offer_converted,
    emit_offer_shown,
)

RAW_LOG_PATH = Path("DevAge/monetization/logs/mergeproof_experiments.jsonl")
SUMMARY_PATH = Path("DevAge/monetization/_generated/experiment_results.jsonl")


class MergeProofOfferBridge:
    """Thin helper for logging offer slot events with experiment context."""

    def __init__(
        self,
        *,
        log_path: Path | str = RAW_LOG_PATH,
        summary_path: Path | str = SUMMARY_PATH,
        slot_experiment_map: Optional[Mapping[str, str]] = None,
    ) -> None:
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.summary_path = Path(summary_path)
        self.summary_path.parent.mkdir(parents=True, exist_ok=True)
        self.slot_experiment_map = dict(slot_experiment_map or {})
        self._samples: Dict[str, Dict[str, float]] = defaultdict(
            lambda: {
                "contacted": 0.0,
                "responded": 0.0,
                "calls": 0.0,
                "deals": 0.0,
                "time_spent_hours": 0.0,
                "revenue_total": 0.0,
            }
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _experiment_id_for_slot(self, slot_id: str) -> str:
        return self.slot_experiment_map.get(slot_id, slot_id)

    def _append_raw(self, payload: Dict[str, Any]) -> None:
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload) + "\n")

    def _write_summary(self, experiment_id: str, ts: str, channel: str) -> None:
        bucket = self._samples[experiment_id]
        contacted = bucket["contacted"] or 0.0
        responded = bucket["responded"] or 0.0
        calls = bucket["calls"] or 0.0
        deals = bucket["deals"] or 0.0
        revenue_total = bucket["revenue_total"] or 0.0

        metrics = {
            "response_rate": responded / contacted if contacted else 0.0,
            "meeting_rate": calls / responded if responded else 0.0,
            "deal_rate": deals / calls if calls else 0.0,
            "revenue_per_contact": revenue_total / contacted if contacted else 0.0,
            "revenue_total": revenue_total,
        }
        samples = {
            "contacted": int(contacted),
            "responded": int(responded),
            "calls": int(calls),
            "deals": int(deals),
            "time_spent_hours": round(bucket["time_spent_hours"], 2),
        }
        summary_entry = {
            "ts": ts,
            "experiment_id": experiment_id,
            "channel": channel,
            "metrics": metrics,
            "samples": samples,
        }
        with self.summary_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(summary_entry) + "\n")

    def _update_counts(self, experiment_id: str, **increments: float) -> None:
        for key, value in increments.items():
            self._samples[experiment_id][key] += value

    # ------------------------------------------------------------------
    # Public logging helpers
    # ------------------------------------------------------------------

    def log_offer_shown(
        self,
        *,
        slot_id: str,
        variant_id: str,
        user_id: str,
        account_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        properties: Optional[Dict[str, Any]] = None,
        dry_run: bool = False,
    ) -> Dict[str, Any]:
        experiment_id = self._experiment_id_for_slot(slot_id)
        envelope = emit_offer_shown(
            source="offer_slot_engine",
            user_id=user_id,
            account_id=account_id,
            correlation_id=correlation_id,
            experiment_id=experiment_id,
            offer_slot_id=slot_id,
            offer_variant_id=variant_id,
            properties=properties or {},
            dry_run=dry_run,
        )
        self._append_raw(envelope["payload"])
        self._update_counts(experiment_id, contacted=1, time_spent_hours=0.01)
        self._write_summary(experiment_id, envelope["payload"]["ts"], channel=slot_id)
        return envelope

    def log_offer_clicked(
        self,
        *,
        slot_id: str,
        variant_id: str,
        user_id: str,
        correlation_id: Optional[str] = None,
        properties: Optional[Dict[str, Any]] = None,
        dry_run: bool = False,
    ) -> Dict[str, Any]:
        experiment_id = self._experiment_id_for_slot(slot_id)
        envelope = emit_offer_clicked(
            source="offer_slot_engine",
            user_id=user_id,
            correlation_id=correlation_id,
            experiment_id=experiment_id,
            offer_slot_id=slot_id,
            offer_variant_id=variant_id,
            properties=properties or {},
            dry_run=dry_run,
        )
        self._append_raw(envelope["payload"])
        self._update_counts(experiment_id, responded=1, calls=1, time_spent_hours=0.05)
        self._write_summary(experiment_id, envelope["payload"]["ts"], channel=slot_id)
        return envelope

    def log_offer_converted(
        self,
        *,
        slot_id: str,
        variant_id: str,
        user_id: str,
        revenue: float,
        currency: str = "USD",
        conversion_event: str = "",
        correlation_id: Optional[str] = None,
        properties: Optional[Dict[str, Any]] = None,
        dry_run: bool = False,
    ) -> Dict[str, Any]:
        experiment_id = self._experiment_id_for_slot(slot_id)
        merged_props = {"conversion_event": conversion_event}
        if properties:
            merged_props.update(properties)

        envelope = emit_offer_converted(
            source="offer_slot_engine",
            user_id=user_id,
            experiment_id=experiment_id,
            offer_slot_id=slot_id,
            offer_variant_id=variant_id,
            amount=revenue,
            currency=currency,
            correlation_id=correlation_id,
            properties=merged_props,
            dry_run=dry_run,
        )
        self._append_raw(envelope["payload"])
        self._update_counts(
            experiment_id,
            deals=1,
            revenue_total=revenue,
            time_spent_hours=0.2,
        )
        self._write_summary(experiment_id, envelope["payload"]["ts"], channel=slot_id)
        return envelope


__all__ = ["MergeProofOfferBridge"]
