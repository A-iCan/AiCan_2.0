"""
Bridge module between MergeProof experiments and OfferSlotEngine configuration.

Goal
-----
Provide a *scientific*, statistically grounded integration layer so that:

  - MergeProof experiments produce structured outcomes (lift, NNP, etc.).
  - OfferSlotEngine receives only *validated* winners as config patches.
  - Every promotion decision is logged with experiment_id, slot_id,
    variant_id, sample sizes, confidence intervals, and a simple NNP score.

This module is intentionally decoupled from the concrete implementation of
OfferSlotEngine. It exposes small, composable data structures and a
`MergeProofOfferSlotCoordinator` that upstream code can call from:

    - CI workflows / Scientific Gate
    - Monetization orchestrators
    - Admin / backoffice tools

NO marketing claims are made here. This is infrastructure for doing the work,
not a guarantee of revenue lift.
"""

from __future__ import annotations

import dataclasses
import json
import logging
import math
import random
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Core data models
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MonetizationHypothesis:
    """
    A single monetization hypothesis, usually mapped 1:1 to a MergeProof
    experiment and an OfferSlotEngine slot.

    Example:
        - experiment_id: "mp-exp-lighthouse-upsell-001"
        - slot_id: "checkout_upsell_banner"
        - description: "Offer MergeProof Lighthouse audits at checkout
                        for users with poor CWV scores."
    """

    experiment_id: str
    slot_id: str
    description: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    expected_value_per_user: Optional[float] = None
    # Prior belief that this hypothesis is net-positive. Used for a rough NNP.
    prior_net_positive_prob: float = 0.5

    def to_dict(self) -> Dict[str, object]:
        d = dataclasses.asdict(self)
        # Ensure datetime is serialized to ISO string for JSON compatibility
        if isinstance(d.get("created_at"), datetime):
            d["created_at"] = d["created_at"].isoformat()
        return d


@dataclass(frozen=True)
class OfferVariantConfig:
    """
    Minimal description of an OfferSlotEngine variant that can be driven
    by MergeProof experiments.

    This struct is intentionally generic. The actual OfferSlotEngine may
    store config in a different shape; upstream code should map between
    the two.

    Fields:
        - variant_id: unique ID within a slot.
        - payload: arbitrary JSON-serializable object describing content.
        - weight: relative traffic allocation (used by upstream router).
    """

    variant_id: str
    payload: Dict[str, object]
    weight: float = 1.0

    def to_dict(self) -> Dict[str, object]:
        return dataclasses.asdict(self)


@dataclass
class VariantTelemetry:
    """
    Per-variant telemetry collected over time.

    We assume binary outcomes (conversion / no conversion) at the level
    of a "session" or "opportunity". This is enough to run a simple
    two-proportion z-test and Wilson confidence intervals.
    """

    exposures: int = 0
    conversions: int = 0

    def record(self, converted: bool) -> None:
        self.exposures += 1
        if converted:
            self.conversions += 1

    @property
    def rate(self) -> float:
        if self.exposures == 0:
            return 0.0
        return self.conversions / self.exposures

    def to_dict(self) -> Dict[str, object]:
        return {
            "exposures": self.exposures,
            "conversions": self.conversions,
            "rate": self.rate,
        }


@dataclass
class ExperimentState:
    """
    Runtime state for a single experiment / slot pairing.

    This is distinct from the hypothesis definition itself. It tracks
    live telemetry and decisions.
    """

    hypothesis: MonetizationHypothesis
    variants: Dict[str, OfferVariantConfig]
    telemetry: Dict[str, VariantTelemetry] = field(default_factory=dict)
    winner_variant_id: Optional[str] = None
    last_evaluated_at: Optional[datetime] = None
    last_decision_reason: Optional[str] = None

    def ensure_variant(self, variant_id: str) -> VariantTelemetry:
        if variant_id not in self.telemetry:
            self.telemetry[variant_id] = VariantTelemetry()
        return self.telemetry[variant_id]

    def record_event(self, variant_id: str, converted: bool) -> None:
        vt = self.ensure_variant(variant_id)
        vt.record(converted)


# ---------------------------------------------------------------------------
# Statistical helpers
# ---------------------------------------------------------------------------


def _wilson_interval(successes: int, trials: int, z: float = 1.96) -> Tuple[float, float]:
    """
    Wilson score interval for a binomial proportion.

    Returns (lower, upper). If trials == 0, returns (0.0, 1.0).
    """
    if trials == 0:
        return 0.0, 1.0

    p_hat = successes / trials
    denom = 1.0 + z**2 / trials
    centre = p_hat + z**2 / (2.0 * trials)
    margin = z * math.sqrt((p_hat * (1 - p_hat) + z**2 / (4.0 * trials)) / trials)

    lower = (centre - margin) / denom
    upper = (centre + margin) / denom
    return max(0.0, lower), min(1.0, upper)


def _two_proportion_z_test(
    s1: int,
    n1: int,
    s2: int,
    n2: int,
) -> float:
    """
    Two-proportion z statistic comparing variant 1 vs variant 2.

    Returns |z|; caller can compare to critical value (e.g., 1.96 for ~5% level).
    If sample sizes are insufficient or degenerate, returns 0.0.
    """
    if n1 == 0 or n2 == 0:
        return 0.0

    p1 = s1 / n1
    p2 = s2 / n2
    p_pool = (s1 + s2) / (n1 + n2)
    denom = math.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2))

    if denom <= 0:
        return 0.0
    return abs((p1 - p2) / denom)


def _rough_nnp_from_z(z_abs: float, prior_net_positive: float) -> float:
    """
    Rough heuristic for Net Negative Probability (NNP).

    We interpret larger |z| as stronger evidence that one variant is better.
    This is not a Bayesian calculation; it is a simple calibration:

        - If z ≈ 0, rely mostly on the prior.
        - As |z| grows, we push NNP toward a small number.

    Returns NNP in [0, 1]; lower is better (less probability of being net-negative).
    """

    # Map z into [0, 1] "confidence" score.
    # z = 0   -> conf = 0
    # z = 2   -> conf ≈ 0.7
    # z = 3   -> conf ≈ 0.9
    conf = 1.0 - math.exp(-0.5 * z_abs**2)

    # If prior_net_positive is high, NNP should start low; otherwise higher.
    prior_nnp = 1.0 - max(0.0, min(1.0, prior_net_positive))

    # Combine: as confidence increases, we trust the data more than the prior.
    # This is deliberately conservative and heuristic.
    mixture = 0.5 + 0.5 * conf  # in [0.5, 1.0]
    nnp = mixture * (1.0 - conf) * 0.5 + (1.0 - mixture) * prior_nnp

    # Clamp
    return max(0.0, min(1.0, nnp))


# ---------------------------------------------------------------------------
# Coordinator
# ---------------------------------------------------------------------------


@dataclass
class MergeProofOfferSlotCoordinator:
    """
    Coordinates MergeProof experiments with OfferSlotEngine configuration.

    Responsibilities:
      - Register hypotheses and associated slot variants.
      - Record exposure / conversion events (usually from runtime telemetry).
      - Evaluate experiments when sample sizes are sufficient.
      - Decide whether to promote a winner based on:
            * min_samples_per_variant
            * two-proportion z-test
            * rough NNP threshold
      - Emit config "patch" objects that other code can apply to the
        OfferSlotEngine configuration.
      - Log every evaluation and decision for later auditing.

    This class is intentionally in-memory. To persist state across runs,
    callers can:
      - Serialize `serialize_state()` to disk / DB.
      - Use `from_serialized_state()` to restore.
    """

    min_samples_per_variant: int = 30
    promotion_z_threshold: float = 1.96  # ~5% significance
    max_acceptable_nnp: float = 0.40
    log_path: Path = field(
        default_factory=lambda: Path("logs/monetization/mergeproof_offer_decisions.jsonl")
    )

    _experiments: Dict[str, ExperimentState] = field(default_factory=dict, init=False)

    # ---- Registration / state management ---------------------------------

    def register_experiment(
        self,
        hypothesis: MonetizationHypothesis,
        variants: Iterable[OfferVariantConfig],
    ) -> None:
        """
        Register or replace an experiment for a given experiment_id.

        This does not perform any promotion; it simply establishes the
        known variants and the associated hypothesis.
        """
        v_map = {v.variant_id: v for v in variants}
        self._experiments[hypothesis.experiment_id] = ExperimentState(
            hypothesis=hypothesis,
            variants=v_map,
        )
        logger.info(
            "Registered MergeProof monetization experiment",
            extra={"experiment_id": hypothesis.experiment_id, "slot_id": hypothesis.slot_id},
        )

    def get_experiment(self, experiment_id: str) -> Optional[ExperimentState]:
        return self._experiments.get(experiment_id)

    def serialize_state(self) -> Dict[str, object]:
        """
        Serialize internal state to a dict suitable for JSON.
        """
        out: Dict[str, object] = {}
        for exp_id, state in self._experiments.items():
            out[exp_id] = {
                "hypothesis": state.hypothesis.to_dict(),
                "variants": {vid: v.to_dict() for vid, v in state.variants.items()},
                "telemetry": {vid: t.to_dict() for vid, t in state.telemetry.items()},
                "winner_variant_id": state.winner_variant_id,
                "last_evaluated_at": state.last_evaluated_at.isoformat()
                if state.last_evaluated_at
                else None,
                "last_decision_reason": state.last_decision_reason,
            }
        return out

    @classmethod
    def from_serialized_state(
        cls,
        serialized: Dict[str, object],
        **kwargs,
    ) -> "MergeProofOfferSlotCoordinator":
        """
        Reconstruct a coordinator from `serialize_state()` output.
        """
        coord = cls(**kwargs)
        for exp_id, payload in serialized.items():
            ph_raw = payload["hypothesis"]
            hyp = MonetizationHypothesis(
                experiment_id=ph_raw["experiment_id"],
                slot_id=ph_raw["slot_id"],
                description=ph_raw["description"],
                created_at=datetime.fromisoformat(ph_raw["created_at"]),
                expected_value_per_user=ph_raw.get("expected_value_per_user"),
                prior_net_positive_prob=ph_raw.get("prior_net_positive_prob", 0.5),
            )
            variants_raw = payload["variants"]
            variants = {
                vid: OfferVariantConfig(
                    variant_id=vr["variant_id"],
                    payload=vr["payload"],
                    weight=vr.get("weight", 1.0),
                )
                for vid, vr in variants_raw.items()
            }
            state = ExperimentState(hypothesis=hyp, variants=variants)
            tele_raw = payload.get("telemetry", {})
            for vid, t in tele_raw.items():
                state.telemetry[vid] = VariantTelemetry(
                    exposures=t.get("exposures", 0),
                    conversions=t.get("conversions", 0),
                )
            state.winner_variant_id = payload.get("winner_variant_id")
            le = payload.get("last_evaluated_at")
            state.last_evaluated_at = datetime.fromisoformat(le) if le else None
            state.last_decision_reason = payload.get("last_decision_reason")
            coord._experiments[exp_id] = state

        return coord

    # ---- Telemetry --------------------------------------------------------

    def record_impression(
        self,
        experiment_id: str,
        variant_id: str,
        converted: bool = False,
    ) -> None:
        """
        Record a single impression for (experiment, variant), optionally
        marking it as converted.

        This should usually be called by runtime telemetry code when
        a slot is shown and when a conversion event occurs.
        """
        state = self.get_experiment(experiment_id)
        if state is None:
            logger.warning(
                "Attempted to record impression for unknown experiment_id",
                extra={"experiment_id": experiment_id, "variant_id": variant_id},
            )
            return

        if variant_id not in state.variants:
            logger.warning(
                "Attempted to record impression for unknown variant_id",
                extra={"experiment_id": experiment_id, "variant_id": variant_id},
            )
            return

        state.record_event(variant_id, converted)

    # ---- Evaluation & promotion -------------------------------------------

    def evaluate_and_maybe_promote(
        self,
        experiment_id: str,
    ) -> Optional[Dict[str, object]]:
        """
        Evaluate experiment statistics and, if conditions are met,
        propose a promotion patch.

        Returns:
            - A dict describing the patch to apply to OfferSlotEngine
              if promotion should occur, or
            - None if:
                * sample sizes are insufficient, or
                * no statistically meaningful winner is found, or
                * NNP is too high.

        The patch schema is intentionally simple and decoupled:

            {
              "experiment_id": "...",
              "slot_id": "...",
              "winner_variant_id": "...",
              "demoted_variants": ["...", "..."],
              "telemetry": {...},
              "decision": {
                  "reason": "...",
                  "z": 2.1,
                  "min_samples_per_variant": 30,
                  "nnP": 0.27,
              }
            }

        Upstream code can then translate this into concrete OfferSlotEngine
        config updates (e.g., set weight=1.0 for winner, 0.0 for others).
        """
        state = self.get_experiment(experiment_id)
        if state is None:
            logger.warning("evaluate_and_maybe_promote: unknown experiment_id", extra={"experiment_id": experiment_id})
            return None

        if len(state.variants) < 2:
            reason = "Need at least 2 variants to evaluate promotion."
            state.last_decision_reason = reason
            self._log_decision(state, promoted=False, extra_reason=reason)
            return None

        # Check sample sizes
        samples_ok = all(
            (state.telemetry.get(vid) or VariantTelemetry()).exposures >= self.min_samples_per_variant
            for vid in state.variants.keys()
        )
        if not samples_ok:
            reason = f"Insufficient samples; require >= {self.min_samples_per_variant} per variant."
            state.last_decision_reason = reason
            self._log_decision(state, promoted=False, extra_reason=reason)
            return None

        # Compute basic stats
        # For simplicity, pick the best-performing variant by observed rate,
        # then compare it to the best competitor via z-test.
        stats: Dict[str, Tuple[float, int, int]] = {}
        for vid in state.variants.keys():
            vt = state.telemetry.get(vid) or VariantTelemetry()
            stats[vid] = (vt.rate, vt.conversions, vt.exposures)

        winner_vid = max(stats.items(), key=lambda kv: kv[1][0])[0]
        loser_vid = max(
            (item for item in stats.items() if item[0] != winner_vid),
            key=lambda kv: kv[1][0],
        )[0]

        w_rate, w_s, w_n = stats[winner_vid]
        l_rate, l_s, l_n = stats[loser_vid]

        z_abs = _two_proportion_z_test(w_s, w_n, l_s, l_n)
        nnp = _rough_nnp_from_z(z_abs, state.hypothesis.prior_net_positive_prob)

        if z_abs < self.promotion_z_threshold:
            reason = f"No statistically robust winner yet (|z|={z_abs:.2f} < {self.promotion_z_threshold})."
            state.last_decision_reason = reason
            self._log_decision(state, promoted=False, extra_reason=reason)
            return None

        if nnp > self.max_acceptable_nnp:
            reason = f"NNP too high ({nnp:.2f} > {self.max_acceptable_nnp:.2f}); promotion skipped."
            state.last_decision_reason = reason
            self._log_decision(state, promoted=False, extra_reason=reason)
            return None

        # At this point we consider the winner promotable.
        state.winner_variant_id = winner_vid
        state.last_evaluated_at = datetime.utcnow()
        state.last_decision_reason = (
            f"Promote {winner_vid}: higher observed rate ({w_rate:.4f} vs {l_rate:.4f}), "
            f"|z|={z_abs:.2f}, NNP={nnp:.2f}."
        )

        demoted = [vid for vid in state.variants.keys() if vid != winner_vid]
        self._log_decision(state, promoted=True)

        patch = {
            "experiment_id": state.hypothesis.experiment_id,
            "slot_id": state.hypothesis.slot_id,
            "winner_variant_id": winner_vid,
            "demoted_variants": demoted,
            "telemetry": {
                vid: {
                    "rate": stats[vid][0],
                    "conversions": stats[vid][1],
                    "exposures": stats[vid][2],
                    "wilson_ci_95": _wilson_interval(stats[vid][1], stats[vid][2]),
                }
                for vid in state.variants.keys()
            },
            "decision": {
                "reason": state.last_decision_reason,
                "z": z_abs,
                "min_samples_per_variant": self.min_samples_per_variant,
                "nnP": nnp,
            },
        }
        return patch

    # ---- Internal logging -------------------------------------------------

    def _log_decision(self, state: ExperimentState, promoted: bool, extra_reason: Optional[str] = None) -> None:
        """
        Append a JSONL decision record to `self.log_path`.
        """
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        rec = {
            "timestamp": datetime.utcnow().isoformat(),
            "experiment_id": state.hypothesis.experiment_id,
            "slot_id": state.hypothesis.slot_id,
            "winner_variant_id": state.winner_variant_id,
            "promoted": promoted,
            "reason": extra_reason or state.last_decision_reason,
            "telemetry": {
                vid: vt.to_dict()
                for vid, vt in state.telemetry.items()
            },
            "min_samples_per_variant": self.min_samples_per_variant,
            "promotion_z_threshold": self.promotion_z_threshold,
            "max_acceptable_nnp": self.max_acceptable_nnp,
        }
        try:
            with self.log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
        except Exception as e:  # pragma: no cover - logging failure should not crash
            logger.exception("Failed to append decision log", extra={"error": str(e)})


# ---------------------------------------------------------------------------
# Simple runtime helper
# ---------------------------------------------------------------------------


def choose_variant_for_impression(
    state: ExperimentState,
    rng: Optional[random.Random] = None,
) -> str:
    """
    Simple helper to pick a variant for a given impression based on
    weights. This is **not** tied to any ML model; it is a deterministic
    weighted random choice.

    Upstream runtime can:

        - Call this when a slot needs a variant.
        - Record the chosen variant_id.
        - Later call `record_impression(..., converted=True)` if a conversion happens.

    If all weights are zero or something goes wrong, we fall back to
    a uniform choice across variants.
    """
    rng = rng or random

    items = list(state.variants.values())
    if not items:
        raise ValueError("No variants configured for experiment")

    weights = [max(0.0, v.weight) for v in items]
    total = sum(weights)

    if total <= 0:
        # Uniform fallback
        return rng.choice(items).variant_id

    r = rng.random() * total
    cum = 0.0
    for v, w in zip(items, weights):
        cum += w
        if r <= cum:
            return v.variant_id

    # Fallback; should not happen in practice.
    return items[-1].variant_id
