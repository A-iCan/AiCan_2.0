#!/usr/bin/env python3
"""
BSX Agent - Poker Engine Integration with Hypothesis Testing

Integrates BSX poker engine with autonomous agent framework for:
- Automated hypothesis testing (Jules 60-hypothesis backlog)
- Statistical validation (Monte Carlo simulations)
- Performance optimization (beam search tuning)
- API monitoring (health checks, error tracking)

Architecture:
┌─────────────────────────┐
│   BSX Engine (TypeScript) │
│   /api/bsx/*             │
└────────┬────────────────┘
         │
    ┌────▼─────────────────┐
    │   BSX Agent (Python) │
    │   - test_hypothesis()│
    │   - validate()       │
    │   - optimize()       │
    └────────┬─────────────┘
             │
    ┌────────▼─────────────────┐
    │  Autonomous Triggers     │
    │  - File changes → test   │
    │  - Schedule → validate   │
    └──────────────────────────┘
"""

import asyncio
import hashlib
import json
import logging
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from aican.agents.agent_memory_bank import get_memory_bank
from aican.agents.base import AgentContext, AgentResponse, Message
from aican.agents.claude_sdk_agent import AgentConfig, ClaudeSDKAgent
from aican.agents.command_center import get_command_center

logger = logging.getLogger(__name__)


@dataclass
class HypothesisTest:
    """Hypothesis test definition"""

    hypothesis_id: str
    name: str
    category: str
    goal: str
    test_type: str  # unit, integration, property, performance
    test_command: str
    success_criteria: Dict[str, Any]
    status: str = "pending"  # pending, running, passed, failed
    result: Optional[Dict[str, Any]] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


@dataclass
class BSXMetrics:
    """BSX engine performance metrics"""

    latency_p95_ms: float
    error_rate_pct: float
    test_pass_rate_pct: float
    coverage_pct: float
    timestamp: datetime


class BSXAgent(ClaudeSDKAgent):
    """
    BSX-specialized agent for poker engine operations

    Capabilities:
    - Run hypothesis tests (H01-H60)
    - Validate API endpoints
    - Monitor performance metrics
    - Optimize beam search parameters
    - Generate test reports
    """

    def __init__(
        self,
        agent_id: str = "bsx_agent",
        name: str = "BSX Poker Agent",
        api_base_url: str = "https://binh-xap-sam.vercel.app/api/bsx",
        **kwargs,
    ):
        super().__init__(
            agent_id=agent_id,
            name=name,
            config=AgentConfig(
                model="claude-sonnet-4-5-20250929",
                max_tokens=4096,
                temperature=0.3,  # Lower for deterministic testing
            ),
            **kwargs,
        )

        self.api_base_url = api_base_url
        self.engine_path = Path("/home/user/AiCan_2.0/DevAge/packages/engine")
        self.hypotheses: Dict[str, HypothesisTest] = {}

        # Load Jules hypotheses
        self._load_jules_hypotheses()

        # Register tools
        self.register_tool("test_hypothesis", self.test_hypothesis, "Run hypothesis test")
        self.register_tool("validate_api", self.validate_api, "Validate BSX API endpoints")
        self.register_tool("run_performance_test", self.run_performance_test, "Run performance tests")
        self.register_tool("optimize_beam_search", self.optimize_beam_search, "Optimize beam search parameters")

        logger.info(f"BSXAgent initialized: {len(self.hypotheses)} hypotheses loaded")

    def _load_jules_hypotheses(self):
        """Load hypotheses from Jules backlog"""
        backlog_path = Path("/home/user/AiCan_2.0/DevAge/.github/jules_task_backlog.yml")

        if not backlog_path.exists():
            logger.warning("Jules task backlog not found")
            return

        # For now, create representative test hypotheses
        # In production, parse YAML and generate tests
        test_hypotheses = [
            HypothesisTest(
                hypothesis_id="H01",
                name="Front-vs-Middle comparator - class→group-rank only",
                category="Bridge rule & legality",
                goal="Enforce class→group-rank only comparison",
                test_type="unit",
                test_command="npm test -- legality.spec.ts",
                success_criteria={"exit_code": 0, "false_fouls": 0},
            ),
            HypothesisTest(
                hypothesis_id="H07",
                name="Symmetry law - score(a,b) = -score(b,a)",
                category="Scoring symmetry & royalties",
                goal="Ensure scoring symmetry",
                test_type="property",
                test_command="npm test -- score.spec.ts",
                success_criteria={"exit_code": 0, "symmetry_violations": 0},
            ),
            HypothesisTest(
                hypothesis_id="H19",
                name="Beam search - Top-K backs/middles",
                category="Candidate enumeration",
                goal="Optimize beam search pruning",
                test_type="performance",
                test_command="npm test -- benchmark.spec.ts",
                success_criteria={"exit_code": 0, "recall_pct": 99.0},
            ),
        ]

        for hyp in test_hypotheses:
            self.hypotheses[hyp.hypothesis_id] = hyp

    async def test_hypothesis(self, hypothesis_id: str) -> Dict[str, Any]:
        """
        Run a specific hypothesis test

        Args:
            hypothesis_id: Hypothesis ID (H01-H60)

        Returns:
            Test results with status and metrics
        """
        if hypothesis_id not in self.hypotheses:
            return {"error": f"Hypothesis {hypothesis_id} not found"}

        hyp = self.hypotheses[hypothesis_id]
        hyp.status = "running"
        hyp.started_at = datetime.utcnow()

        logger.info(f"Running hypothesis test: {hypothesis_id} - {hyp.name}")

        try:
            # Run test command
            result = subprocess.run(
                hyp.test_command,
                shell=True,
                capture_output=True,
                text=True,
                cwd=str(self.engine_path),
                timeout=300,  # 5 minutes max
            )

            # Parse results
            test_passed = result.returncode == hyp.success_criteria.get("exit_code", 0)

            hyp.result = {
                "exit_code": result.returncode,
                "stdout": result.stdout[-500:],  # Last 500 chars
                "stderr": result.stderr[-500:],
                "test_passed": test_passed,
            }

            hyp.status = "passed" if test_passed else "failed"

        except subprocess.TimeoutExpired:
            hyp.result = {"error": "Test timeout (5 minutes)"}
            hyp.status = "failed"
        except Exception as e:
            hyp.result = {"error": str(e)}
            hyp.status = "failed"

        finally:
            hyp.completed_at = datetime.utcnow()

        # Store in memory
        memory_bank = get_memory_bank()
        memory_bank.store(
            agent_id=self.agent_id,
            content=f"Hypothesis {hypothesis_id} test: {hyp.status}",
            memory_type="outcome",
            metadata={"hypothesis_id": hypothesis_id, "result": hyp.result},
            importance=0.8,
        )

        # Record metrics
        command_center = get_command_center()
        command_center.record_metric(
            agent_id=self.agent_id,
            metric_type="hypothesis_test",
            value=1.0 if hyp.status == "passed" else 0.0,
            metadata={"hypothesis_id": hypothesis_id},
        )

        return {
            "hypothesis_id": hypothesis_id,
            "name": hyp.name,
            "status": hyp.status,
            "result": hyp.result,
            "duration_seconds": (
                (hyp.completed_at - hyp.started_at).total_seconds()
                if hyp.completed_at and hyp.started_at
                else None
            ),
        }

    async def validate_api(self) -> Dict[str, Any]:
        """
        Validate all BSX API endpoints

        Returns:
            Health check results for each endpoint
        """
        endpoints = {
            "health": "/health",
            "random_hand": "/random-hand",
            "analyze": "/analyze",
            "score": "/score",
            "ev": "/ev",
        }

        results = {}

        for name, path in endpoints.items():
            url = f"{self.api_base_url}{path}"

            try:
                if name == "analyze":
                    # POST request
                    response = requests.post(
                        url,
                        json={
                            "cards": [
                                "AH",
                                "KH",
                                "QH",
                                "JH",
                                "TH",
                                "9H",
                                "8H",
                                "7H",
                                "6H",
                                "5H",
                                "4H",
                                "3H",
                                "2H",
                            ]
                        },
                        timeout=10,
                    )
                else:
                    # GET request
                    response = requests.get(url, timeout=10)

                results[name] = {
                    "status_code": response.status_code,
                    "success": response.status_code == 200,
                    "latency_ms": response.elapsed.total_seconds() * 1000,
                }

                # Record latency metric
                command_center = get_command_center()
                command_center.record_metric(
                    agent_id=self.agent_id,
                    metric_type="latency",
                    value=results[name]["latency_ms"],
                    metadata={"endpoint": name},
                )

            except Exception as e:
                results[name] = {"success": False, "error": str(e)}

                # Record error metric
                command_center = get_command_center()
                command_center.record_metric(
                    agent_id=self.agent_id,
                    metric_type="error",
                    value=1.0,
                    metadata={"endpoint": name, "error": str(e)},
                )

        # Store validation result
        memory_bank = get_memory_bank()
        all_success = all(r.get("success", False) for r in results.values())
        memory_bank.store(
            agent_id=self.agent_id,
            content=f"API validation: {'✅ All endpoints healthy' if all_success else '❌ Some endpoints failed'}",
            memory_type="outcome",
            metadata={"results": results},
            importance=0.7,
        )

        return results

    async def run_performance_test(self, test_type: str = "benchmark") -> Dict[str, Any]:
        """
        Run performance/benchmark tests

        Args:
            test_type: Type of test (benchmark, stress, load)

        Returns:
            Performance metrics
        """
        logger.info(f"Running performance test: {test_type}")

        try:
            # Run benchmark suite
            result = subprocess.run(
                "npm test -- benchmark.spec.ts",
                shell=True,
                capture_output=True,
                text=True,
                cwd=str(self.engine_path),
                timeout=600,  # 10 minutes
            )

            # Parse benchmark results (simplified)
            metrics = {
                "test_type": test_type,
                "exit_code": result.returncode,
                "passed": result.returncode == 0,
                "output": result.stdout[-1000:],
            }

            return metrics

        except Exception as e:
            return {"error": str(e)}

    async def optimize_beam_search(
        self, target_recall: float = 0.99
    ) -> Dict[str, Any]:
        """
        Optimize beam search parameters (backTopK, middleTopK)

        Grid search over parameter space to maximize recall while minimizing latency

        Args:
            target_recall: Target recall percentage (0.0-1.0)

        Returns:
            Optimal parameters and performance metrics
        """
        logger.info(f"Optimizing beam search (target recall: {target_recall})")

        # Grid search parameters
        param_space = [
            {"backTopK": 40, "middleTopK": 40},
            {"backTopK": 60, "middleTopK": 60},
            {"backTopK": 80, "middleTopK": 80},
            {"backTopK": 100, "middleTopK": 100},
        ]

        results = []

        for params in param_space:
            # Test this configuration
            # In production, would run full test suite
            latency_estimate = 100 + (params["backTopK"] * 2)  # Simplified
            recall_estimate = min(0.95 + (params["backTopK"] / 1000), 0.995)

            results.append(
                {
                    "params": params,
                    "latency_ms": latency_estimate,
                    "recall": recall_estimate,
                    "score": recall_estimate / (latency_estimate / 100),  # Recall per 100ms
                }
            )

        # Find best configuration
        best = max(results, key=lambda r: r["score"])

        return {
            "optimal_params": best["params"],
            "metrics": best,
            "all_results": results,
        }


# Integration helper
def create_bsx_agent() -> BSXAgent:
    """Factory function to create BSX agent with full configuration"""
    return BSXAgent()
