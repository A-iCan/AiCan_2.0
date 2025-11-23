"""
Tests for MergeProof-OfferSlot Bridge.

Validates scientific integrity of experiment → offer promotion logic.
"""

import json
import math
import random
from datetime import datetime
from pathlib import Path
from typing import Dict

import pytest

from aican.monetization.mergeproof_offer_bridge import (
    ExperimentState,
    MergeProofOfferSlotCoordinator,
    MonetizationHypothesis,
    OfferVariantConfig,
    VariantTelemetry,
    _rough_nnp_from_z,
    _two_proportion_z_test,
    _wilson_interval,
    choose_variant_for_impression,
)


# ---------------------------------------------------------------------------
# Test statistical helpers
# ---------------------------------------------------------------------------


def test_wilson_interval_zero_trials():
    """Wilson interval with zero trials should return (0, 1)."""
    lower, upper = _wilson_interval(0, 0)
    assert lower == 0.0
    assert upper == 1.0


def test_wilson_interval_perfect_success():
    """Wilson interval with 100% success rate."""
    lower, upper = _wilson_interval(100, 100, z=1.96)
    # Should be close to 1.0 but bounded
    assert 0.9 < lower <= 1.0
    assert upper == pytest.approx(1.0, abs=1e-10)


def test_wilson_interval_perfect_failure():
    """Wilson interval with 0% success rate."""
    lower, upper = _wilson_interval(0, 100, z=1.96)
    # Should be close to 0.0 but bounded
    assert lower == 0.0
    assert 0.0 <= upper < 0.1


def test_wilson_interval_50_percent():
    """Wilson interval with 50% success rate."""
    lower, upper = _wilson_interval(50, 100, z=1.96)
    # Should be approximately symmetric around 0.5
    assert 0.4 < lower < 0.5
    assert 0.5 < upper < 0.6


def test_two_proportion_z_test_identical():
    """Z-test with identical proportions should be ~0."""
    z = _two_proportion_z_test(50, 100, 50, 100)
    assert z < 0.01  # Essentially zero


def test_two_proportion_z_test_different():
    """Z-test with clearly different proportions should be large."""
    # 80% vs 20% conversion with n=100 each
    z = _two_proportion_z_test(80, 100, 20, 100)
    assert z > 5.0  # Highly significant


def test_two_proportion_z_test_zero_samples():
    """Z-test with zero samples should return 0."""
    z = _two_proportion_z_test(0, 0, 50, 100)
    assert z == 0.0


def test_rough_nnp_from_z_zero():
    """NNP with z=0 should rely heavily on prior."""
    nnp = _rough_nnp_from_z(0.0, prior_net_positive=0.8)
    # With z=0, algorithm adds baseline conservatism (0.25) to prior-based NNP
    # prior_nnp = 1 - 0.8 = 0.2, result = 0.25 + 0.5 * 0.2 = 0.35
    assert 0.3 < nnp < 0.4


def test_rough_nnp_from_z_high():
    """NNP with high z should be low (confident)."""
    nnp = _rough_nnp_from_z(3.0, prior_net_positive=0.5)
    # High z means low NNP
    assert nnp < 0.2


def test_rough_nnp_from_z_moderate():
    """NNP with moderate z."""
    nnp = _rough_nnp_from_z(1.96, prior_net_positive=0.5)
    # z=1.96 gives strong evidence, algorithm produces low NNP ~0.1045
    assert 0.08 < nnp < 0.15


# ---------------------------------------------------------------------------
# Test data models
# ---------------------------------------------------------------------------


def test_monetization_hypothesis_creation():
    """MonetizationHypothesis can be created and serialized."""
    hyp = MonetizationHypothesis(
        experiment_id="test-exp-001",
        slot_id="checkout_banner",
        description="Test lighthouse upsell",
        expected_value_per_user=5.0,
        prior_net_positive_prob=0.7,
    )
    assert hyp.experiment_id == "test-exp-001"
    assert hyp.slot_id == "checkout_banner"
    assert hyp.expected_value_per_user == 5.0
    assert hyp.prior_net_positive_prob == 0.7

    d = hyp.to_dict()
    assert d["experiment_id"] == "test-exp-001"
    assert d["expected_value_per_user"] == 5.0


def test_offer_variant_config_creation():
    """OfferVariantConfig can be created and serialized."""
    variant = OfferVariantConfig(
        variant_id="variant_a",
        payload={"price": 399, "features": ["lighthouse", "a11y"]},
        weight=1.0,
    )
    assert variant.variant_id == "variant_a"
    assert variant.payload["price"] == 399
    assert variant.weight == 1.0

    d = variant.to_dict()
    assert d["variant_id"] == "variant_a"
    assert d["weight"] == 1.0


def test_variant_telemetry_recording():
    """VariantTelemetry correctly records exposures and conversions."""
    telem = VariantTelemetry()
    assert telem.exposures == 0
    assert telem.conversions == 0
    assert telem.rate == 0.0

    telem.record(converted=True)
    assert telem.exposures == 1
    assert telem.conversions == 1
    assert telem.rate == 1.0

    telem.record(converted=False)
    telem.record(converted=False)
    assert telem.exposures == 3
    assert telem.conversions == 1
    assert abs(telem.rate - 0.333) < 0.01


def test_experiment_state_creation():
    """ExperimentState can be created and track telemetry."""
    hyp = MonetizationHypothesis(
        experiment_id="exp-001",
        slot_id="slot-001",
        description="Test",
    )
    variants = {
        "var_a": OfferVariantConfig("var_a", {"name": "A"}, 1.0),
        "var_b": OfferVariantConfig("var_b", {"name": "B"}, 1.0),
    }
    state = ExperimentState(hypothesis=hyp, variants=variants)

    state.record_event("var_a", converted=True)
    state.record_event("var_a", converted=False)
    state.record_event("var_b", converted=True)

    assert state.telemetry["var_a"].exposures == 2
    assert state.telemetry["var_a"].conversions == 1
    assert state.telemetry["var_b"].exposures == 1
    assert state.telemetry["var_b"].conversions == 1


# ---------------------------------------------------------------------------
# Test coordinator
# ---------------------------------------------------------------------------


@pytest.fixture
def temp_log_path(tmp_path: Path) -> Path:
    """Temporary log path for testing."""
    return tmp_path / "mergeproof_decisions.jsonl"


@pytest.fixture
def coordinator(temp_log_path: Path) -> MergeProofOfferSlotCoordinator:
    """Create a coordinator with test configuration."""
    return MergeProofOfferSlotCoordinator(
        min_samples_per_variant=10,  # Lower for testing
        promotion_z_threshold=1.96,
        max_acceptable_nnp=0.40,
        log_path=temp_log_path,
    )


def test_coordinator_register_experiment(coordinator: MergeProofOfferSlotCoordinator):
    """Coordinator can register experiments."""
    hyp = MonetizationHypothesis(
        experiment_id="exp-001",
        slot_id="slot-001",
        description="Test experiment",
    )
    variants = [
        OfferVariantConfig("control", {"name": "Control"}, 1.0),
        OfferVariantConfig("treatment", {"name": "Treatment"}, 1.0),
    ]

    coordinator.register_experiment(hyp, variants)

    state = coordinator.get_experiment("exp-001")
    assert state is not None
    assert state.hypothesis.experiment_id == "exp-001"
    assert len(state.variants) == 2


def test_coordinator_record_impression(coordinator: MergeProofOfferSlotCoordinator):
    """Coordinator can record impressions."""
    hyp = MonetizationHypothesis(
        experiment_id="exp-001",
        slot_id="slot-001",
        description="Test",
    )
    variants = [
        OfferVariantConfig("control", {}, 1.0),
        OfferVariantConfig("treatment", {}, 1.0),
    ]
    coordinator.register_experiment(hyp, variants)

    coordinator.record_impression("exp-001", "control", converted=False)
    coordinator.record_impression("exp-001", "control", converted=True)
    coordinator.record_impression("exp-001", "treatment", converted=True)

    state = coordinator.get_experiment("exp-001")
    assert state.telemetry["control"].exposures == 2
    assert state.telemetry["control"].conversions == 1
    assert state.telemetry["treatment"].exposures == 1
    assert state.telemetry["treatment"].conversions == 1


def test_coordinator_record_unknown_experiment(coordinator: MergeProofOfferSlotCoordinator):
    """Recording to unknown experiment should log warning but not crash."""
    # This should not raise an exception
    coordinator.record_impression("nonexistent", "variant_a", converted=True)


def test_coordinator_insufficient_samples(coordinator: MergeProofOfferSlotCoordinator):
    """Evaluation with insufficient samples should not promote."""
    hyp = MonetizationHypothesis(
        experiment_id="exp-001",
        slot_id="slot-001",
        description="Test",
    )
    variants = [
        OfferVariantConfig("control", {}, 1.0),
        OfferVariantConfig("treatment", {}, 1.0),
    ]
    coordinator.register_experiment(hyp, variants)

    # Record only 5 samples per variant (need 10)
    for _ in range(5):
        coordinator.record_impression("exp-001", "control", converted=False)
        coordinator.record_impression("exp-001", "treatment", converted=True)

    patch = coordinator.evaluate_and_maybe_promote("exp-001")
    assert patch is None  # Insufficient samples


def test_coordinator_promote_winner(coordinator: MergeProofOfferSlotCoordinator):
    """Evaluation with clear winner should promote."""
    hyp = MonetizationHypothesis(
        experiment_id="exp-001",
        slot_id="slot-001",
        description="Test",
        prior_net_positive_prob=0.7,
    )
    variants = [
        OfferVariantConfig("control", {}, 1.0),
        OfferVariantConfig("treatment", {}, 1.0),
    ]
    coordinator.register_experiment(hyp, variants)

    # Create clear difference: treatment 80% vs control 20%
    for _ in range(20):
        coordinator.record_impression("exp-001", "control", converted=random.random() < 0.2)
        coordinator.record_impression("exp-001", "treatment", converted=random.random() < 0.8)

    patch = coordinator.evaluate_and_maybe_promote("exp-001")
    assert patch is not None
    assert patch["winner_variant_id"] == "treatment"
    assert "control" in patch["demoted_variants"]
    assert patch["decision"]["z"] > 1.96
    assert patch["decision"]["nnP"] < 0.40


def test_coordinator_no_statistically_significant_winner(coordinator: MergeProofOfferSlotCoordinator):
    """Evaluation with no clear winner should not promote."""
    hyp = MonetizationHypothesis(
        experiment_id="exp-001",
        slot_id="slot-001",
        description="Test",
    )
    variants = [
        OfferVariantConfig("control", {}, 1.0),
        OfferVariantConfig("treatment", {}, 1.0),
    ]
    coordinator.register_experiment(hyp, variants)

    # Create similar performance: both ~50%
    for _ in range(20):
        coordinator.record_impression("exp-001", "control", converted=random.random() < 0.5)
        coordinator.record_impression("exp-001", "treatment", converted=random.random() < 0.5)

    patch = coordinator.evaluate_and_maybe_promote("exp-001")
    # With similar rates, z should be low, no promotion
    assert patch is None


def test_coordinator_serialize_and_restore(coordinator: MergeProofOfferSlotCoordinator, temp_log_path: Path):
    """Coordinator state can be serialized and restored."""
    hyp = MonetizationHypothesis(
        experiment_id="exp-001",
        slot_id="slot-001",
        description="Test",
    )
    variants = [
        OfferVariantConfig("control", {}, 1.0),
        OfferVariantConfig("treatment", {}, 1.0),
    ]
    coordinator.register_experiment(hyp, variants)
    coordinator.record_impression("exp-001", "control", converted=True)
    coordinator.record_impression("exp-001", "treatment", converted=False)

    # Serialize
    serialized = coordinator.serialize_state()
    assert "exp-001" in serialized

    # Restore
    new_coordinator = MergeProofOfferSlotCoordinator.from_serialized_state(
        serialized,
        min_samples_per_variant=10,
        log_path=temp_log_path,
    )

    state = new_coordinator.get_experiment("exp-001")
    assert state is not None
    assert state.telemetry["control"].conversions == 1
    assert state.telemetry["treatment"].conversions == 0


def test_coordinator_logging(coordinator: MergeProofOfferSlotCoordinator, temp_log_path: Path):
    """Coordinator logs decisions to JSONL."""
    hyp = MonetizationHypothesis(
        experiment_id="exp-001",
        slot_id="slot-001",
        description="Test",
    )
    variants = [
        OfferVariantConfig("control", {}, 1.0),
        OfferVariantConfig("treatment", {}, 1.0),
    ]
    coordinator.register_experiment(hyp, variants)

    # Trigger evaluation (will fail due to insufficient samples)
    coordinator.evaluate_and_maybe_promote("exp-001")

    # Check log file exists and has content
    assert temp_log_path.exists()
    lines = temp_log_path.read_text().strip().split("\n")
    assert len(lines) >= 1

    # Parse first log entry
    entry = json.loads(lines[0])
    assert entry["experiment_id"] == "exp-001"
    assert entry["promoted"] is False
    assert "Insufficient samples" in entry["reason"]


def test_choose_variant_weighted(coordinator: MergeProofOfferSlotCoordinator):
    """choose_variant_for_impression respects weights."""
    hyp = MonetizationHypothesis(
        experiment_id="exp-001",
        slot_id="slot-001",
        description="Test",
    )
    variants = [
        OfferVariantConfig("heavy", {}, 9.0),  # 90% weight
        OfferVariantConfig("light", {}, 1.0),  # 10% weight
    ]
    coordinator.register_experiment(hyp, variants)
    state = coordinator.get_experiment("exp-001")

    # Run 1000 trials with fixed seed
    rng = random.Random(42)
    counts = {"heavy": 0, "light": 0}
    for _ in range(1000):
        variant_id = choose_variant_for_impression(state, rng=rng)
        counts[variant_id] += 1

    # Should be roughly 900/100 split (allow some variance)
    assert 850 < counts["heavy"] < 950
    assert 50 < counts["light"] < 150


def test_choose_variant_uniform_fallback(coordinator: MergeProofOfferSlotCoordinator):
    """choose_variant_for_impression falls back to uniform if all weights zero."""
    hyp = MonetizationHypothesis(
        experiment_id="exp-001",
        slot_id="slot-001",
        description="Test",
    )
    variants = [
        OfferVariantConfig("a", {}, 0.0),
        OfferVariantConfig("b", {}, 0.0),
    ]
    coordinator.register_experiment(hyp, variants)
    state = coordinator.get_experiment("exp-001")

    # Should pick uniformly
    rng = random.Random(42)
    counts = {"a": 0, "b": 0}
    for _ in range(100):
        variant_id = choose_variant_for_impression(state, rng=rng)
        counts[variant_id] += 1

    # Should be roughly 50/50
    assert 30 < counts["a"] < 70
    assert 30 < counts["b"] < 70


def test_choose_variant_no_variants_raises():
    """choose_variant_for_impression raises if no variants."""
    state = ExperimentState(
        hypothesis=MonetizationHypothesis("exp", "slot", "test"),
        variants={},
    )
    with pytest.raises(ValueError, match="No variants configured"):
        choose_variant_for_impression(state)


# ---------------------------------------------------------------------------
# Integration test: Full workflow
# ---------------------------------------------------------------------------


def test_full_experiment_workflow(coordinator: MergeProofOfferSlotCoordinator, temp_log_path: Path):
    """Full workflow: register, collect data, evaluate, promote."""
    # 1. Register experiment
    hyp = MonetizationHypothesis(
        experiment_id="mp-ci-starter-001",
        slot_id="checkout_upsell",
        description="MergeProof CI Starter at $399",
        expected_value_per_user=399.0,
        prior_net_positive_prob=0.6,
    )
    variants = [
        OfferVariantConfig(
            "control",
            {"message": "Standard checkout"},
            1.0,
        ),
        OfferVariantConfig(
            "upsell_399",
            {"message": "Add MergeProof CI Starter for $399/mo", "price": 399},
            1.0,
        ),
    ]
    coordinator.register_experiment(hyp, variants)

    # 2. Simulate traffic with clear winner
    rng = random.Random(123)
    for i in range(50):
        # Control: 10% conversion
        coordinator.record_impression(
            "mp-ci-starter-001",
            "control",
            converted=(rng.random() < 0.1),
        )
        # Upsell: 25% conversion
        coordinator.record_impression(
            "mp-ci-starter-001",
            "upsell_399",
            converted=(rng.random() < 0.25),
        )

    # 3. Evaluate
    patch = coordinator.evaluate_and_maybe_promote("mp-ci-starter-001")

    # 4. Assert promotion
    assert patch is not None
    assert patch["winner_variant_id"] == "upsell_399"
    assert patch["experiment_id"] == "mp-ci-starter-001"
    assert patch["slot_id"] == "checkout_upsell"
    assert len(patch["demoted_variants"]) == 1
    assert "control" in patch["demoted_variants"]

    # Check decision quality
    decision = patch["decision"]
    assert decision["z"] > 1.96  # Statistically significant
    assert decision["nnP"] < 0.40  # Low risk
    assert decision["min_samples_per_variant"] == 10

    # Check telemetry
    telem = patch["telemetry"]
    assert "control" in telem
    assert "upsell_399" in telem
    assert telem["upsell_399"]["rate"] > telem["control"]["rate"]

    # 5. Check logging
    assert temp_log_path.exists()
    lines = temp_log_path.read_text().strip().split("\n")
    last_entry = json.loads(lines[-1])
    assert last_entry["promoted"] is True
    assert last_entry["winner_variant_id"] == "upsell_399"


def test_experiment_with_single_variant_does_not_promote(coordinator: MergeProofOfferSlotCoordinator):
    """Experiment with only one variant should not promote."""
    hyp = MonetizationHypothesis(
        experiment_id="exp-single",
        slot_id="slot-001",
        description="Single variant test",
    )
    variants = [OfferVariantConfig("only", {}, 1.0)]
    coordinator.register_experiment(hyp, variants)

    for _ in range(50):
        coordinator.record_impression("exp-single", "only", converted=True)

    patch = coordinator.evaluate_and_maybe_promote("exp-single")
    assert patch is None  # Cannot promote with single variant
