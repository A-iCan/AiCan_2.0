#!/usr/bin/env python3
"""
PR Review Triage System

Intelligent PR prioritization to reduce review load from 300 to 50 immediate PRs.
Risk-based scoring per SOP v24.0 Section 1.1.

Performance Targets:
- Review load: 300 → 50 P0/P1 PRs (83% reduction)
- Risk factors: Security, production, complexity, test coverage
- Priority levels: P0 (critical), P1 (high), P2 (medium), P3 (low)

Authority: Standard Operating Procedure v24.1
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class PRMetadata(BaseModel):
    """PR metadata for triage."""
    
    pr_number: int
    title: str
    description: str = ""
    files_changed: List[str] = Field(default_factory=list)
    lines_added: int = 0
    lines_deleted: int = 0
    has_tests: bool = False
    author: str = ""
    labels: List[str] = Field(default_factory=list)


class TriageResult(BaseModel):
    """PR triage result."""
    
    pr_number: int
    priority: str  # "P0", "P1", "P2", "P3"
    risk_score: float  # 0.0-1.0
    factors: Dict[str, Any]
    reasoning: str
    recommended_action: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class PRTriage:
    """
    PR review triage system with risk-based prioritization.
    
    Priority Levels:
    - P0 (Critical): Security, hotfixes, production issues
    - P1 (High): Features with tests, significant changes
    - P2 (Medium): Refactoring, improvements
    - P3 (Low): Docs, style, comments
    
    Usage:
        triage = PRTriage()
        pr = PRMetadata(
            pr_number=123,
            title="fix: SQL injection in login",
            files_changed=["auth/login.py"]
        )
        result = triage.evaluate(pr)
        print(f"Priority: {result.priority} (risk: {result.risk_score:.2f})")
    """
    
    def __init__(self):
        self.agent_id = "pr_triage"
        self.triage_history: List[TriageResult] = []
        
        # Risk scoring weights
        self.weights = {
            "security": 0.40,
            "production": 0.25,
            "complexity": 0.20,
            "test_coverage": 0.15,
        }
    
    def detect_security_risk(self, pr: PRMetadata) -> float:
        """Detect security-related changes (0.0-1.0)."""
        risk = 0.0
        
        # Keywords in title/description
        security_keywords = [
            "security", "vulnerability", "exploit", "injection",
            "xss", "csrf", "auth", "authentication", "password",
            "token", "secret", "credential", "encryption"
        ]
        
        text = f"{pr.title} {pr.description}".lower()
        
        for keyword in security_keywords:
            if keyword in text:
                risk = max(risk, 0.9)
                break
        
        # Security-sensitive files
        security_files = [
            "auth", "login", "password", "secret", "token",
            "credential", "encryption", "security"
        ]
        
        for filepath in pr.files_changed:
            filepath_lower = filepath.lower()
            for pattern in security_files:
                if pattern in filepath_lower:
                    risk = max(risk, 0.8)
                    break
        
        return risk
    
    def detect_production_impact(self, pr: PRMetadata) -> float:
        """Detect production impact (0.0-1.0)."""
        risk = 0.0
        
        # Production keywords
        production_keywords = [
            "hotfix", "critical", "urgent", "production",
            "deploy", "release", "rollback", "outage"
        ]
        
        text = f"{pr.title} {pr.description}".lower()
        
        for keyword in production_keywords:
            if keyword in text:
                risk = max(risk, 0.8)
                break
        
        # Labels indicating urgency
        urgent_labels = ["hotfix", "critical", "p0", "urgent"]
        for label in pr.labels:
            if label.lower() in urgent_labels:
                risk = max(risk, 0.9)
                break
        
        return risk
    
    def calculate_complexity(self, pr: PRMetadata) -> float:
        """Calculate PR complexity (0.0-1.0)."""
        complexity = 0.0
        
        # Lines changed factor
        total_lines = pr.lines_added + pr.lines_deleted
        complexity += min(total_lines / 1000.0, 1.0) * 0.5
        
        # Files changed factor
        complexity += min(len(pr.files_changed) / 20.0, 1.0) * 0.3
        
        # Large refactoring indicator
        if total_lines > 500:
            complexity += 0.2
        
        return min(complexity, 1.0)
    
    def evaluate_test_coverage(self, pr: PRMetadata) -> float:
        """
        Evaluate test coverage risk (0.0-1.0).
        
        Higher score = higher risk (no tests)
        """
        # No tests = high risk
        if not pr.has_tests and pr.lines_added > 50:
            return 0.8
        
        # Has tests but large change
        if pr.has_tests and pr.lines_added > 500:
            return 0.3
        
        # Has tests, normal change
        if pr.has_tests:
            return 0.1
        
        # Small change without tests
        return 0.4
    
    def calculate_risk_score(self, pr: PRMetadata) -> Tuple[float, Dict[str, float]]:
        """
        Calculate overall risk score (0.0-1.0).
        
        Returns (risk_score, factor_breakdown)
        """
        factors = {
            "security": self.detect_security_risk(pr),
            "production": self.detect_production_impact(pr),
            "complexity": self.calculate_complexity(pr),
            "test_coverage": self.evaluate_test_coverage(pr),
        }
        
        # Weighted sum
        risk_score = sum(
            factors[key] * self.weights[key]
            for key in factors
        )
        
        return risk_score, factors
    
    def assign_priority(self, risk_score: float, factors: Dict[str, float]) -> str:
        """
        Assign priority based on risk score.
        
        P0 (Critical): Security or production issues
        P1 (High): Risk >= 0.6 or significant changes
        P2 (Medium): Risk 0.3-0.6
        P3 (Low): Risk < 0.3
        """
        # Security or production always P0
        if factors["security"] > 0.7 or factors["production"] > 0.7:
            return "P0"
        
        # High overall risk
        if risk_score >= 0.6:
            return "P1"
        
        # Medium risk
        if risk_score >= 0.3:
            return "P2"
        
        # Low risk
        return "P3"
    
    def evaluate(self, pr: PRMetadata) -> TriageResult:
        """
        Evaluate PR and assign priority.
        
        Returns triage decision with priority and reasoning.
        """
        # Calculate risk
        risk_score, factors = self.calculate_risk_score(pr)
        
        # Assign priority
        priority = self.assign_priority(risk_score, factors)
        
        # Build reasoning
        reasons = []
        if factors["security"] > 0.5:
            reasons.append(f"Security risk: {factors['security']:.0%}")
        if factors["production"] > 0.5:
            reasons.append(f"Production impact: {factors['production']:.0%}")
        if factors["complexity"] > 0.5:
            reasons.append(f"High complexity: {factors['complexity']:.0%}")
        if factors["test_coverage"] > 0.5:
            reasons.append(f"Test coverage concern: {factors['test_coverage']:.0%}")
        
        if not reasons:
            reasons.append("Low risk, routine change")
        
        # Recommended action
        action_map = {
            "P0": "IMMEDIATE REVIEW REQUIRED - Security/production critical",
            "P1": "High priority review - Schedule within 24 hours",
            "P2": "Medium priority - Review within 1 week",
            "P3": "Low priority - Review when capacity available",
        }
        
        result = TriageResult(
            pr_number=pr.pr_number,
            priority=priority,
            risk_score=risk_score,
            factors=factors,
            reasoning="; ".join(reasons),
            recommended_action=action_map[priority],
        )
        
        self.triage_history.append(result)
        
        return result
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get triage statistics."""
        if not self.triage_history:
            return {
                "total_triaged": 0,
                "priority_distribution": {},
            }
        
        total = len(self.triage_history)
        priority_counts = {"P0": 0, "P1": 0, "P2": 0, "P3": 0}
        
        for triage in self.triage_history:
            priority_counts[triage.priority] += 1
        
        # Calculate immediate review count (P0 + P1)
        immediate = priority_counts["P0"] + priority_counts["P1"]
        
        return {
            "total_triaged": total,
            "priority_distribution": {
                "P0": f"{priority_counts['P0']} ({priority_counts['P0'] / total * 100:.0f}%)",
                "P1": f"{priority_counts['P1']} ({priority_counts['P1'] / total * 100:.0f}%)",
                "P2": f"{priority_counts['P2']} ({priority_counts['P2'] / total * 100:.0f}%)",
                "P3": f"{priority_counts['P3']} ({priority_counts['P3'] / total * 100:.0f}%)",
            },
            "immediate_review_count": immediate,
            "deferred_count": total - immediate,
            "reduction_rate": f"{(total - immediate) / total * 100:.0f}%",
        }


def test_pr_triage():
    """Test PR triage with sample PRs."""
    
    print("=== PR Triage System Test ===\n")
    
    triage = PRTriage()
    
    # Sample PRs
    test_prs = [
        PRMetadata(
            pr_number=101,
            title="fix: SQL injection vulnerability in login",
            description="Critical security fix",
            files_changed=["auth/login.py"],
            lines_added=10,
            lines_deleted=5,
            has_tests=True,
        ),
        PRMetadata(
            pr_number=102,
            title="feat: Add user profile page",
            description="New feature with tests",
            files_changed=["pages/profile.tsx", "tests/profile.test.ts"],
            lines_added=250,
            lines_deleted=0,
            has_tests=True,
        ),
        PRMetadata(
            pr_number=103,
            title="docs: Update README",
            description="Documentation improvements",
            files_changed=["README.md"],
            lines_added=20,
            lines_deleted=5,
            has_tests=False,
        ),
        PRMetadata(
            pr_number=104,
            title="hotfix: Production API timeout",
            description="Critical production issue",
            files_changed=["api/server.py"],
            lines_added=15,
            lines_deleted=3,
            has_tests=True,
            labels=["hotfix", "p0"],
        ),
        PRMetadata(
            pr_number=105,
            title="refactor: Clean up utility functions",
            description="Code quality improvement",
            files_changed=["utils/helpers.py"],
            lines_added=100,
            lines_deleted=80,
            has_tests=False,
        ),
    ]
    
    print("Triaging 5 PRs:\n")
    
    for pr in test_prs:
        result = triage.evaluate(pr)
        print(f"PR #{pr.pr_number}: {pr.title[:60]}")
        print(f"  Priority: {result.priority}")
        print(f"  Risk Score: {result.risk_score:.2f}")
        print(f"  Factors: Security={result.factors['security']:.2f}, Production={result.factors['production']:.2f}")
        print(f"  Reasoning: {result.reasoning}")
        print(f"  Action: {result.recommended_action}")
        print()
    
    # Statistics
    stats = triage.get_statistics()
    print("=== Statistics ===")
    print(json.dumps(stats, indent=2))
    print()
    
    print(f"Review Load Reduction: {stats['reduction_rate']}")
    print(f"Immediate reviews: {stats['immediate_review_count']}/{stats['total_triaged']} (P0+P1)")
    print(f"Deferred reviews: {stats['deferred_count']}/{stats['total_triaged']} (P2+P3)")


if __name__ == "__main__":
    test_pr_triage()

