#!/usr/bin/env python
"""
MergeProof EV Gate (SOP v25.2 Compliant).

Computes expected monetary value (EV) of an experiment from its manifest and
applies thresholds from DevAge/governance/promotion_gate_config.yaml.

Includes statistical validation (n≥30, power analysis) per SOP §6.

Usage (local):
    python scripts/mergeproof_ev_gate.py \
        --manifest experiments/2025/ev-2025-001__outbound.yaml

Usage (CI):
    python scripts/mergeproof_ev_gate.py \
        --manifest "$MERGEPROOF_EXPERIMENT_MANIFEST" \
        --pr-number "$PR_NUMBER" \
        --labels "$PR_LABELS_JSON" \
        --output-json artifacts/mergeproof_ev.json
"""

import argparse
import json
import math
import os
import sys
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    sys.stderr.write("ERROR: PyYAML is required (pip install pyyaml)\n")
    sys.exit(1)


CONFIG_PATH = Path("DevAge/governance/promotion_gate_config.yaml")


def emit_verification(agent_id: str, command: str, output: str) -> Dict[str, Any]:
    """Emit verification block per SOP §5."""
    return {
        "command": command,
        "output": output,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent_id": agent_id,
    }


def compute_power(
    baseline_rate: float,
    effect_size: float,
    sample_size: int,
    alpha: float = 0.05,
    test_type: str = "two_sided",
) -> float:
    """
    Compute statistical power for hypothesis test (SOP §6).

    Uses proper binomial test power calculation with baseline rate.
    For production, use statsmodels.stats.power for more accurate calculations.

    Args:
        baseline_rate: Baseline conversion rate (0.0 to 1.0)
        effect_size: Relative improvement (e.g. 0.2 for 20% uplift)
        sample_size: Sample size (n)
        alpha: Significance level (default 0.05)
        test_type: "one_sided" or "two_sided"

    Returns:
        Power (0.0 to 1.0)
    """
    # Validate inputs
    if not (0.0 <= baseline_rate <= 1.0):
        raise ValueError(f"baseline_rate must be in [0, 1]: {baseline_rate}")
    if sample_size < 1:
        raise ValueError(f"sample_size must be >= 1: {sample_size}")
    
    # Calculate new rate after uplift
    new_rate = baseline_rate * (1.0 + effect_size)
    if new_rate > 1.0:
        new_rate = 1.0  # Cap at 100%
    
    # Use statsmodels if available, otherwise fallback to approximation
    try:
        from statsmodels.stats.power import proportion_power
        power = proportion_power(
            prop1=new_rate,
            prop2=baseline_rate,
            nobs=sample_size,
            alpha=alpha,
            alternative='two-sided' if test_type == "two_sided" else 'larger'
        )
        return float(power)
    except ImportError:
        # Fallback: Z-test approximation for binomial proportions
        # Standard error for difference in proportions
        se = math.sqrt(
            (baseline_rate * (1 - baseline_rate) + new_rate * (1 - new_rate)) / sample_size
        )
        if se == 0:
            return 1.0 if new_rate != baseline_rate else 0.0
        
        # Effect size in standard errors
        z_effect = abs(new_rate - baseline_rate) / se
        
        # Z-score for alpha
        z_alpha = 1.96 if test_type == "two_sided" else 1.645
        
        # Power calculation
        z_beta = z_effect - z_alpha
        power = 0.5 + 0.5 * math.erf(z_beta / math.sqrt(2))
        return max(0.0, min(1.0, power))


@dataclass
class EVResult:
    """EV gate result with statistical validation."""
    ok: bool
    profile: str
    ev_usd: float
    baseline_rate: float
    expected_relative_uplift: float
    size_of_audience: int
    value_per_success: float
    cost_of_experiment: float
    downside_cost: float
    threshold_usd: Optional[float]
    reason: str
    statistical_validity: Dict[str, Any]
    verification: Dict[str, Any]


def load_yaml(path: Path) -> Dict[str, Any]:
    """Load YAML file."""
    if not path.is_file():
        raise FileNotFoundError(f"YAML file not found at {path}")
    try:
        with path.open("r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except (yaml.YAMLError, IOError) as e:
        raise RuntimeError(f"Failed to load YAML: {e}") from e


def validate_manifest_pr_number(manifest: Dict[str, Any], pr_number: Optional[int]) -> None:
    """Validate that manifest pr_number matches PR number (security check)."""
    manifest_pr = manifest.get("pr_number")
    if manifest_pr is None:
        raise ValueError("Manifest missing pr_number field")
    if pr_number is not None and manifest_pr != pr_number:
        raise ValueError(f"Manifest pr_number ({manifest_pr}) != PR number ({pr_number})")


def validate_inputs(manifest: Dict[str, Any], config: Dict[str, Any]) -> None:
    """Validate manifest inputs (comprehensive bounds checking + NaN/Inf checks)."""
    ev_model = manifest.get("ev_model", {})
    if not ev_model:
        raise ValueError("ev_model missing from manifest")
    
    baseline_rate_raw = ev_model.get("baseline_rate")
    if baseline_rate_raw is None:
        raise ValueError("baseline_rate missing from ev_model")
    
    try:
        baseline_rate = float(baseline_rate_raw)
    except (TypeError, ValueError) as e:
        raise ValueError(f"baseline_rate must be numeric: {e}") from e
    
    # NaN/Inf checks
    if not math.isfinite(baseline_rate):
        raise ValueError(f"baseline_rate must be finite: {baseline_rate}")
    
    expected_relative_uplift_raw = ev_model.get("expected_relative_uplift")
    if expected_relative_uplift_raw is None:
        raise ValueError("expected_relative_uplift missing from ev_model")
    
    try:
        expected_relative_uplift = float(expected_relative_uplift_raw)
    except (TypeError, ValueError) as e:
        raise ValueError(f"expected_relative_uplift must be numeric: {e}") from e
    
    if not math.isfinite(expected_relative_uplift):
        raise ValueError(f"expected_relative_uplift must be finite: {expected_relative_uplift}")
    
    size_of_audience_raw = ev_model.get("size_of_audience")
    if size_of_audience_raw is None:
        raise ValueError("size_of_audience missing from ev_model")
    
    try:
        size_of_audience = int(size_of_audience_raw)
    except (TypeError, ValueError) as e:
        raise ValueError(f"size_of_audience must be integer: {e}") from e
    
    # Bounds checking
    if baseline_rate < 0 or baseline_rate > 1:
        raise ValueError(f"baseline_rate out of range [0, 1]: {baseline_rate}")
    
    # Check if uplift could exceed 100% conversion rate
    if baseline_rate * (1.0 + expected_relative_uplift) > 1.0:
        raise ValueError(
            f"baseline_rate * (1 + uplift) > 1.0: "
            f"{baseline_rate} * (1 + {expected_relative_uplift}) = "
            f"{baseline_rate * (1.0 + expected_relative_uplift)}"
        )
    
    if size_of_audience < 1:
        raise ValueError(f"size_of_audience must be >= 1: {size_of_audience}")
    
    profile = manifest.get("profile", "monetization")
    profile_cfg = (config.get("profiles") or {}).get(profile, {})
    max_expected_relative_uplift = float(profile_cfg.get("max_expected_relative_uplift", 10.0))
    
    if abs(expected_relative_uplift) > max_expected_relative_uplift:
        raise ValueError(
            f"expected_relative_uplift={expected_relative_uplift} exceeds "
            f"max_allowed={max_expected_relative_uplift}"
        )


def compute_ev(manifest: Dict[str, Any], config: Dict[str, Any], labels: List[str], pr_number: Optional[int] = None) -> EVResult:
    """Compute EV and validate statistical rigor."""
    # Validate manifest PR number matches PR number (security check)
    if pr_number is not None:
        validate_manifest_pr_number(manifest, pr_number)
    
    profile = manifest.get("profile", "monetization")
    ev_model = manifest["ev_model"]

    baseline_rate = float(ev_model["baseline_rate"])
    expected_relative_uplift = float(ev_model["expected_relative_uplift"])
    size_of_audience = int(ev_model["size_of_audience"])
    value_per_success = float(ev_model["value_per_success"])
    cost_of_experiment = float(ev_model["cost_of_experiment"])
    downside_cost = float(ev_model.get("downside_cost", 0.0))

    # Validate inputs
    validate_inputs(manifest, config)

    profile_cfg = (config.get("profiles") or {}).get(profile, {})
    require_ev = bool(profile_cfg.get("require_ev", profile == "monetization"))
    ev_threshold_usd = float(profile_cfg.get("ev_threshold_usd", 0.0))
    max_expected_relative_uplift = float(profile_cfg.get("max_expected_relative_uplift", 10.0))
    allow_negative_ev_labels = set(profile_cfg.get("allow_negative_ev_with_label", []))
    
    # Statistical validation (SOP §6)
    require_statistical_validity = bool(profile_cfg.get("require_statistical_validity", profile == "monetization"))
    min_sample_size = int(profile_cfg.get("min_sample_size", 30))
    min_power = float(profile_cfg.get("min_power", 0.80))

    # Statistical validity checks
    statistical_validity = {
        "n": size_of_audience,
        "n_ge_30": size_of_audience >= min_sample_size,
        "power": None,
        "power_ge_0_80": None,
        "valid": False,
    }
    
    if require_statistical_validity:
        power = compute_power(
            baseline_rate=baseline_rate,
            effect_size=abs(expected_relative_uplift),
            sample_size=size_of_audience,
            alpha=0.05,
            test_type="two_sided",
        )
        statistical_validity["power"] = power
        statistical_validity["power_ge_0_80"] = power >= min_power
        statistical_validity["valid"] = (
            size_of_audience >= min_sample_size and power >= min_power
        )
    else:
        statistical_validity["valid"] = True  # Not required for this profile

    # EV calculation: (uplift successes * value) - cost - downside
    expected_successes_baseline = baseline_rate * size_of_audience
    expected_successes_new = expected_successes_baseline * (1.0 + expected_relative_uplift)
    delta_successes = expected_successes_new - expected_successes_baseline

    gross_gain = delta_successes * value_per_success
    ev_usd = gross_gain - cost_of_experiment - downside_cost

    # Decision logic
    ok = True
    reason_parts = []

    if not require_ev:
        reason_parts.append(f"profile={profile} does not require EV gate")
        threshold = None
    else:
        threshold = float(ev_threshold_usd)
        
        # Check statistical validity first (SOP §6)
        if require_statistical_validity and not statistical_validity["valid"]:
            ok = False
            n_status = "PASS" if statistical_validity["n_ge_30"] else f"FAIL (n={size_of_audience} < {min_sample_size})"
            power_status = "PASS" if (statistical_validity["power_ge_0_80"] is True) else f"FAIL (power={statistical_validity['power']:.3f} < {min_power})"
            reason_parts.append(
                f"Statistical validity FAILED: n≥30={n_status}, power≥0.80={power_status}"
            )
        
        # Check EV threshold
        elif ev_usd >= threshold:
            reason_parts.append(
                f"EV {ev_usd:.2f} >= threshold {threshold:.2f} (profile={profile})"
            )
        else:
            label_set = set(labels)
            if allow_negative_ev_labels.intersection(label_set):
                reason_parts.append(
                    f"EV {ev_usd:.2f} < threshold {threshold:.2f} but override label present"
                )
            else:
                ok = False
                reason_parts.append(
                    f"EV {ev_usd:.2f} < threshold {threshold:.2f} and no override label present"
                )

    # Generate verification block
    verification = emit_verification(
        agent_id="mergeproof_ev_gate",
        command=f"python scripts/mergeproof_ev_gate.py --manifest {manifest.get('id', 'unknown')}",
        output=f"EV={ev_usd:.2f}, ok={ok}, reason={reason_parts[0] if reason_parts else 'unknown'}",
    )

    return EVResult(
        ok=ok,
        profile=profile,
        ev_usd=ev_usd,
        baseline_rate=baseline_rate,
        expected_relative_uplift=expected_relative_uplift,
        size_of_audience=size_of_audience,
        value_per_success=value_per_success,
        cost_of_experiment=cost_of_experiment,
        downside_cost=downside_cost,
        threshold_usd=threshold,
        reason="; ".join(reason_parts),
        statistical_validity=statistical_validity,
        verification=verification,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True, help="Path to experiment manifest YAML.")
    parser.add_argument("--pr-number", type=int, help="GitHub PR number (for logging).")
    parser.add_argument(
        "--labels",
        help="JSON array of PR labels, e.g. '[\"mergeproof-auto\",\"outbound\"]'.",
        default="[]",
    )
    parser.add_argument("--output-json", help="Path to write JSON result (for CI).")
    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    labels = json.loads(args.labels or "[]")
    if not isinstance(labels, list):
        sys.stderr.write("ERROR: --labels must be JSON list\n")
        return 1

    try:
        manifest = load_yaml(manifest_path)
        config = load_yaml(CONFIG_PATH)
        result = compute_ev(manifest, config, labels, pr_number=args.pr_number)
    except Exception as exc:  # pylint: disable=broad-except
        result_json = {
            "ok": False,
            "error": str(exc),
            "ev_usd": None,
            "profile": None,
            "verification": emit_verification(
                agent_id="mergeproof_ev_gate",
                command=f"python scripts/mergeproof_ev_gate.py --manifest {manifest_path}",
                output=f"Exception: {exc}",
            ),
        }
        if args.output_json:
            out_path = Path(args.output_json)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            # Atomic write per SOP §5
            tmp_path = Path(f"{out_path}.tmp.{os.getpid()}")
            try:
                with tmp_path.open("w", encoding="utf-8") as f:
                    json.dump(result_json, f, indent=2, sort_keys=True)
                tmp_path.rename(out_path)
            except Exception as e:
                if tmp_path.exists():
                    tmp_path.unlink()
                sys.stderr.write(f"[ERROR] mergeproof_ev_gate: failed to write output: {e}\n")
        sys.stderr.write(f"EV gate FAILED: {exc}\n")
        return 1

    result_json = {
        **asdict(result),
        "manifest_id": manifest.get("id"),
        "pr_number": args.pr_number,
        "experiment_type": manifest.get("experiment_type"),
    }

    if args.output_json:
        out_path = Path(args.output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        # Atomic write per SOP §5
        tmp_path = Path(f"{out_path}.tmp.{os.getpid()}")
        try:
            with tmp_path.open("w", encoding="utf-8") as f:
                json.dump(result_json, f, indent=2, sort_keys=True)
            tmp_path.rename(out_path)
        except Exception as e:
            if tmp_path.exists():
                tmp_path.unlink()
            sys.stderr.write(f"[ERROR] mergeproof_ev_gate: failed to write output: {e}\n")
            return 1

    if result.ok:
        print(f"EV gate PASSED: {result.reason}")
        return 0
    sys.stderr.write(f"EV gate FAILED: {result.reason}\n")
    return 1


if __name__ == "__main__":
    sys.exit(main())

