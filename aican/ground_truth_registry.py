#!/usr/bin/env python3
"""
Ground Truth Registry (GTR) - Single Source of Truth for System State

Core Problem It Solves:
  - Status files lie about system state
  - Agents claim "READY" without real verification
  - Fallback/dry-run modes mask actual failures
  - No authoritative check before Team Bus posts

Solution:
  GTR is a verification layer that enforces actual execution testing
  BEFORE any agent can claim success. Uses:
  1. Credential validation (tokens actually work, not just present)
  2. Service health checks (APIs respond, not just configured)
  3. Execution reality tests (actual behavior, not dry-run mode)
  4. Guard enforcement (mandatory checks, not optional)
  5. Real-time status (computed from verified tests, not status files)

Author: CC (Claude Code)
Date: 2025-11-20
SOP: v25.2 (Anti-Hallucination Protocol)
"""

import json
import sys
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from enum import Enum
import hashlib


class VerificationStatus(Enum):
    """Status of verification checks."""
    VERIFIED = "verified"
    FAILED = "failed"
    PENDING = "pending"
    STALE = "stale"


class ComponentType(Enum):
    """Types of system components."""
    CREDENTIAL = "credential"
    SERVICE = "service"
    AGENT = "agent"
    SCRIPT = "script"
    EXECUTION = "execution"


class GroundTruthRegistry:
    """
    Single authoritative source for system state.

    NOT based on:
      - Status files
      - Claims in CLAUDE.md
      - Team Bus messages
      - Presence checks

    Based ONLY on:
      - Actual execution tests
      - Real credential validation
      - Service health responses
      - Measured outcomes
    """

    def __init__(self, registry_dir: Path = None):
        """Initialize Ground Truth Registry."""
        if registry_dir is None:
            registry_dir = Path("/Users/nguythe/AiCan_2.0/aican/ground_truth")

        self.registry_dir = registry_dir
        self.registry_dir.mkdir(parents=True, exist_ok=True)

        self.state_file = self.registry_dir / "state.json"
        self.history_file = self.registry_dir / "history.jsonl"

        self.state = self._load_state()
        self.ttl_seconds = 3600  # 1 hour cache for health checks

    def _load_state(self) -> Dict:
        """Load current registry state."""
        if self.state_file.exists():
            try:
                with open(self.state_file) as f:
                    return json.load(f)
            except Exception as e:
                print(f"Warning: Could not load state: {e}")

        return {
            "credentials": {},
            "services": {},
            "agents": {},
            "scripts": {},
            "executions": {},
            "last_updated": None,
            "version": "1.0"
        }

    def _save_state(self) -> None:
        """Persist registry state to disk."""
        self.state["last_updated"] = datetime.now().isoformat()
        try:
            with open(self.state_file, "w") as f:
                json.dump(self.state, f, indent=2)
        except Exception as e:
            print(f"ERROR: Could not save state: {e}")

    def _log_history(self, event: Dict) -> None:
        """Log verification event to history."""
        event["timestamp"] = datetime.now().isoformat()
        try:
            with open(self.history_file, "a") as f:
                f.write(json.dumps(event) + "\n")
        except Exception as e:
            print(f"Warning: Could not log history: {e}")

    def _is_stale(self, last_verified: str) -> bool:
        """Check if verification is stale."""
        if not last_verified:
            return True
        try:
            verified_time = datetime.fromisoformat(last_verified)
            return datetime.now() - verified_time > timedelta(seconds=self.ttl_seconds)
        except:
            return True

    # =========================================================================
    # CREDENTIAL VALIDATION (NOT just presence checks)
    # =========================================================================

    def verify_credential(
        self,
        credential_id: str,
        credential_type: str,
        validator_func
    ) -> Tuple[bool, str]:
        """
        Verify that a credential is valid (not just present).

        Args:
            credential_id: Unique credential identifier
            credential_type: Type of credential (api_key, token, etc.)
            validator_func: Callable that returns (bool, error_message)

        Returns:
            (success, error_message)
        """

        # Check cache (use cached result if not stale)
        if credential_id in self.state["credentials"]:
            cred_state = self.state["credentials"][credential_id]
            if not self._is_stale(cred_state.get("last_verified")):
                if cred_state["status"] == VerificationStatus.VERIFIED.value:
                    return True, None
                else:
                    return False, cred_state.get("error", "Credential validation failed")

        # Run actual validation
        try:
            success, error = validator_func()

            # Store result
            self.state["credentials"][credential_id] = {
                "type": credential_type,
                "status": VerificationStatus.VERIFIED.value if success else VerificationStatus.FAILED.value,
                "error": error,
                "last_verified": datetime.now().isoformat()
            }

            # Log event
            self._log_history({
                "event": "credential_verified",
                "credential_id": credential_id,
                "success": success,
                "error": error
            })

            self._save_state()
            return success, error

        except Exception as e:
            error = str(e)
            self.state["credentials"][credential_id] = {
                "type": credential_type,
                "status": VerificationStatus.FAILED.value,
                "error": error,
                "last_verified": datetime.now().isoformat()
            }
            self._log_history({
                "event": "credential_verification_exception",
                "credential_id": credential_id,
                "error": error
            })
            self._save_state()
            return False, error

    # =========================================================================
    # SERVICE HEALTH CHECKS (Actual connectivity, not just configuration)
    # =========================================================================

    def verify_service_health(
        self,
        service_id: str,
        health_check_func
    ) -> Tuple[bool, Dict]:
        """
        Verify that a service is actually responding.

        Args:
            service_id: Unique service identifier
            health_check_func: Callable that returns (bool, metrics_dict)

        Returns:
            (healthy, metrics)
        """

        # Check cache
        if service_id in self.state["services"]:
            service_state = self.state["services"][service_id]
            if not self._is_stale(service_state.get("last_checked")):
                if service_state["status"] == VerificationStatus.VERIFIED.value:
                    return True, service_state.get("metrics", {})

        # Run actual health check
        try:
            healthy, metrics = health_check_func()

            # Store result
            self.state["services"][service_id] = {
                "status": VerificationStatus.VERIFIED.value if healthy else VerificationStatus.FAILED.value,
                "metrics": metrics,
                "last_checked": datetime.now().isoformat()
            }

            # Log event
            self._log_history({
                "event": "service_health_checked",
                "service_id": service_id,
                "healthy": healthy,
                "metrics": metrics
            })

            self._save_state()
            return healthy, metrics

        except Exception as e:
            metrics = {"error": str(e)}
            self.state["services"][service_id] = {
                "status": VerificationStatus.FAILED.value,
                "metrics": metrics,
                "last_checked": datetime.now().isoformat()
            }
            self._log_history({
                "event": "service_health_check_exception",
                "service_id": service_id,
                "error": str(e)
            })
            self._save_state()
            return False, metrics

    # =========================================================================
    # EXECUTION REALITY CHECKS (Actual behavior, not dry-run mode)
    # =========================================================================

    def verify_execution(
        self,
        execution_id: str,
        execution_func,
        success_criteria
    ) -> Tuple[bool, Dict]:
        """
        Verify that execution actually works (not just prepared/dry-run).

        Args:
            execution_id: Unique execution identifier
            execution_func: Callable that returns (success, metrics)
            success_criteria: Dict of required metrics and thresholds

        Returns:
            (success, results)
        """

        # Never use cache for executions (always test actual behavior)
        try:
            success, metrics = execution_func()

            # Validate against success criteria
            criteria_met = True
            failures = []

            for metric_name, threshold in success_criteria.items():
                actual = metrics.get(metric_name)
                if actual is None:
                    criteria_met = False
                    failures.append(f"Missing metric: {metric_name}")
                elif threshold.get("type") == "minimum":
                    if actual < threshold.get("value"):
                        criteria_met = False
                        failures.append(
                            f"{metric_name}: {actual} < {threshold['value']}"
                        )
                elif threshold.get("type") == "maximum":
                    if actual > threshold.get("value"):
                        criteria_met = False
                        failures.append(
                            f"{metric_name}: {actual} > {threshold['value']}"
                        )
                elif threshold.get("type") == "equals":
                    if actual != threshold.get("value"):
                        criteria_met = False
                        failures.append(
                            f"{metric_name}: {actual} != {threshold['value']}"
                        )

            # Store result
            final_success = success and criteria_met

            self.state["executions"][execution_id] = {
                "status": VerificationStatus.VERIFIED.value if final_success else VerificationStatus.FAILED.value,
                "metrics": metrics,
                "criteria_met": criteria_met,
                "failures": failures,
                "executed_at": datetime.now().isoformat()
            }

            # Log event
            self._log_history({
                "event": "execution_tested",
                "execution_id": execution_id,
                "success": final_success,
                "metrics": metrics,
                "criteria_failures": failures
            })

            self._save_state()
            return final_success, {
                "metrics": metrics,
                "criteria_met": criteria_met,
                "failures": failures
            }

        except Exception as e:
            self.state["executions"][execution_id] = {
                "status": VerificationStatus.FAILED.value,
                "metrics": {},
                "error": str(e),
                "executed_at": datetime.now().isoformat()
            }
            self._log_history({
                "event": "execution_test_exception",
                "execution_id": execution_id,
                "error": str(e)
            })
            self._save_state()
            return False, {"error": str(e)}

    # =========================================================================
    # SCRIPT GUARD ENFORCEMENT (Mandatory, not optional)
    # =========================================================================

    def verify_script_exists(self, script_path: Path) -> Tuple[bool, str]:
        """Verify that a required script exists and is executable."""
        script_id = str(script_path)

        if not script_path.exists():
            error = f"Script not found: {script_path}"
            self.state["scripts"][script_id] = {
                "status": VerificationStatus.FAILED.value,
                "error": error,
                "checked_at": datetime.now().isoformat()
            }
            self._save_state()
            return False, error

        if not os.access(script_path, os.X_OK):
            error = f"Script not executable: {script_path}"
            self.state["scripts"][script_id] = {
                "status": VerificationStatus.FAILED.value,
                "error": error,
                "checked_at": datetime.now().isoformat()
            }
            self._save_state()
            return False, error

        self.state["scripts"][script_id] = {
            "status": VerificationStatus.VERIFIED.value,
            "error": None,
            "checked_at": datetime.now().isoformat()
        }
        self._save_state()
        return True, None

    # =========================================================================
    # AGENT CAPABILITY VERIFICATION
    # =========================================================================

    def register_agent_capability(
        self,
        agent_id: str,
        capability: str,
        verified: bool,
        evidence: Dict = None
    ) -> None:
        """Register what an agent can actually do (based on real tests)."""

        if agent_id not in self.state["agents"]:
            self.state["agents"][agent_id] = {
                "capabilities": {}
            }

        self.state["agents"][agent_id]["capabilities"][capability] = {
            "verified": verified,
            "evidence": evidence or {},
            "registered_at": datetime.now().isoformat()
        }

        self._log_history({
            "event": "agent_capability_registered",
            "agent_id": agent_id,
            "capability": capability,
            "verified": verified
        })

        self._save_state()

    def get_agent_capabilities(self, agent_id: str) -> Dict:
        """Get verified capabilities for an agent."""
        if agent_id not in self.state["agents"]:
            return {}
        return self.state["agents"][agent_id].get("capabilities", {})

    # =========================================================================
    # ENFORCEMENT: Block operations unless verified
    # =========================================================================

    def can_post_to_team_bus(self, phase: str, requirements: List[Tuple[str, bool]]) -> Tuple[bool, List[str]]:
        """
        Determine if an operation can post to Team Bus.

        Args:
            phase: Phase identifier (e.g., "Phase6-H0M005")
            requirements: List of (requirement_name, is_met) tuples

        Returns:
            (can_post, list_of_unmet_requirements)
        """

        unmet = [name for name, met in requirements if not met]
        can_post = len(unmet) == 0

        # Log decision
        self._log_history({
            "event": "team_bus_post_decision",
            "phase": phase,
            "can_post": can_post,
            "unmet_requirements": unmet
        })

        return can_post, unmet

    # =========================================================================
    # STATUS REPORTING (Real state, not guesses)
    # =========================================================================

    def get_system_status(self) -> Dict:
        """Get current overall system status."""

        # Calculate statistics
        total_credentials = len(self.state["credentials"])
        verified_credentials = sum(
            1 for c in self.state["credentials"].values()
            if c["status"] == VerificationStatus.VERIFIED.value
        )

        total_services = len(self.state["services"])
        healthy_services = sum(
            1 for s in self.state["services"].values()
            if s["status"] == VerificationStatus.VERIFIED.value
        )

        total_executions = len(self.state["executions"])
        successful_executions = sum(
            1 for e in self.state["executions"].values()
            if e["status"] == VerificationStatus.VERIFIED.value
        )

        return {
            "credentials": {
                "total": total_credentials,
                "verified": verified_credentials,
                "percentage": (verified_credentials / total_credentials * 100) if total_credentials > 0 else 0
            },
            "services": {
                "total": total_services,
                "healthy": healthy_services,
                "percentage": (healthy_services / total_services * 100) if total_services > 0 else 0
            },
            "executions": {
                "total": total_executions,
                "successful": successful_executions,
                "percentage": (successful_executions / total_executions * 100) if total_executions > 0 else 0
            },
            "agents": {
                "registered": len(self.state["agents"]),
                "details": self.state["agents"]
            },
            "overall_health": self._calculate_health_score(),
            "last_updated": self.state.get("last_updated")
        }

    def _calculate_health_score(self) -> float:
        """Calculate overall system health (0-1)."""
        if not self.state["credentials"] and not self.state["services"] and not self.state["executions"]:
            return 0.0  # Uninitialized system

        scores = []

        # Credential health
        if self.state["credentials"]:
            verified = sum(
                1 for c in self.state["credentials"].values()
                if c["status"] == VerificationStatus.VERIFIED.value
            )
            scores.append(verified / len(self.state["credentials"]))

        # Service health
        if self.state["services"]:
            healthy = sum(
                1 for s in self.state["services"].values()
                if s["status"] == VerificationStatus.VERIFIED.value
            )
            scores.append(healthy / len(self.state["services"]))

        # Execution health
        if self.state["executions"]:
            successful = sum(
                1 for e in self.state["executions"].values()
                if e["status"] == VerificationStatus.VERIFIED.value
            )
            scores.append(successful / len(self.state["executions"]))

        return sum(scores) / len(scores) if scores else 0.0

    def print_status(self) -> None:
        """Print human-readable status report."""
        status = self.get_system_status()

        print("\n" + "=" * 80)
        print("🔍 GROUND TRUTH REGISTRY - SYSTEM STATUS")
        print("=" * 80)
        print()

        print("📋 CREDENTIALS")
        cred = status["credentials"]
        print(f"  Verified: {cred['verified']}/{cred['total']} ({cred['percentage']:.1f}%)")

        print("\n🔌 SERVICES")
        svc = status["services"]
        print(f"  Healthy: {svc['healthy']}/{svc['total']} ({svc['percentage']:.1f}%)")

        print("\n⚙️  EXECUTIONS")
        exe = status["executions"]
        print(f"  Successful: {exe['successful']}/{exe['total']} ({exe['percentage']:.1f}%)")

        print("\n🤖 AGENTS")
        print(f"  Registered: {status['agents']['registered']}")
        for agent_id, agent_data in status["agents"].items():
            verified_caps = sum(
                1 for cap_data in agent_data.get("capabilities", {}).values()
                if cap_data.get("verified")
            )
            total_caps = len(agent_data.get("capabilities", {}))
            print(f"    - {agent_id}: {verified_caps}/{total_caps} capabilities verified")

        print("\n💚 OVERALL HEALTH")
        health = status["overall_health"]
        health_bar = "█" * int(health * 20) + "░" * (20 - int(health * 20))
        print(f"  {health_bar} {health:.1%}")

        print("\n" + "=" * 80)
        print()


if __name__ == "__main__":
    # Example usage
    gtr = GroundTruthRegistry()
    gtr.print_status()
