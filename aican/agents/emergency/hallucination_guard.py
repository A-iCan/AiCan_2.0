#!/usr/bin/env python3
"""
Hallucination Detection Guard

Pattern-based claim extraction and verification against repository state.
Implements quality assurance per SOP v24.0 Section 1.1.

Performance Targets:
- Hallucination rate: 5% → 2% (60% reduction)
- Detection method: Pattern matching + file/git verification
- Block threshold: >10% unverified claims

Authority: Standard Operating Procedure v24.1
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field


class Claim(BaseModel):
    """Extracted claim from agent response."""
    
    claim_text: str
    claim_type: str  # "file_exists", "test_passed", "metric_value", "status"
    verification_method: str
    verified: bool = False
    evidence: Optional[str] = None


class VerificationResult(BaseModel):
    """Hallucination guard verification result."""
    
    response_id: str
    total_claims: int
    verified_claims: int
    unverified_claims: int
    hallucination_rate: float
    should_block: bool
    claims: List[Claim]
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class HallucinationGuard:
    """
    Hallucination detection and verification guard.
    
    Verifies agent claims against:
    - Git repository state
    - File system
    - Execution history  
    - Bus logs
    
    Usage:
        guard = HallucinationGuard()
        response = "Created emergency_allocator.py with 100% test coverage"
        result = guard.verify(response, response_id="resp-001")
        
        if result.should_block:
            print(f"BLOCKED: {result.hallucination_rate:.1%} hallucination rate")
    """
    
    def __init__(self, project_root: str = "/Users/nguythe/DevAge", block_threshold: float = 0.10):
        self.agent_id = "hallucination_guard"
        self.project_root = Path(project_root)
        self.block_threshold = block_threshold
        self.verification_history: List[VerificationResult] = []
    
    def extract_claims(self, response: str) -> List[Claim]:
        """
        Extract verifiable claims from response.
        
        Patterns:
        - File references: "created X.py", "file Y exists"
        - Test claims: "100% passing", "all tests pass"
        - Metrics: "latency reduced to X", "cost savings Y%"
        - Status: "deployed", "production ready", "operational"
        """
        claims = []
        
        # Pattern 1: File creation/existence
        file_patterns = [
            r"created?\s+([a-zA-Z0-9_/\.]+\.(?:py|js|ts|yml|yaml|md))",
            r"file\s+([a-zA-Z0-9_/\.]+\.(?:py|js|ts|yml|yaml|md))\s+(?:exists|created)",
            r"implemented\s+([a-zA-Z0-9_/\.]+\.py)",
        ]
        
        for pattern in file_patterns:
            matches = re.finditer(pattern, response, re.IGNORECASE)
            for match in matches:
                filepath = match.group(1)
                claims.append(Claim(
                    claim_text=match.group(0),
                    claim_type="file_exists",
                    verification_method=f"check file: {filepath}",
                ))
        
        # Pattern 2: Test success claims
        test_patterns = [
            r"(\d+%)\s+(?:test|passing)",
            r"all tests (?:pass|passed)",
            r"(\d+/\d+)\s+tests?\s+(?:pass|passing)",
        ]
        
        for pattern in test_patterns:
            matches = re.finditer(pattern, response, re.IGNORECASE)
            for match in matches:
                claims.append(Claim(
                    claim_text=match.group(0),
                    claim_type="test_passed",
                    verification_method="verify test execution",
                ))
        
        # Pattern 3: Deployment/operational status
        status_patterns = [
            r"\b(?:deployed|production\s+ready|operational)\b",
        ]
        
        for pattern in status_patterns:
            matches = re.finditer(pattern, response, re.IGNORECASE)
            for match in matches:
                claims.append(Claim(
                    claim_text=match.group(0),
                    claim_type="status",
                    verification_method="verify deployment artifacts",
                ))
        
        return claims
    
    def verify_file_claim(self, claim: Claim) -> Tuple[bool, Optional[str]]:
        """Verify file existence claim."""
        # Extract filename from claim
        filepath_match = re.search(r'([a-zA-Z0-9_/\.]+\.(?:py|js|ts|yml|yaml|md))', claim.claim_text)
        if not filepath_match:
            return False, "Could not parse filename"
        
        filepath = filepath_match.group(1)
        
        # Try absolute path first
        full_path = self.project_root / filepath
        
        # Also try relative to common directories
        search_paths = [
            full_path,
            self.project_root / "aican" / "agents" / filepath,
            self.project_root / "aican" / "agents" / "emergency" / filepath,
        ]
        
        for path in search_paths:
            if path.exists() and path.is_file():
                return True, f"File exists at {path}"
        
        return False, f"File not found at {filepath}"
    
    def verify_test_claim(self, claim: Claim) -> Tuple[bool, Optional[str]]:
        """Verify test execution claim."""
        # For this implementation, check if test results exist
        # In production, would check actual test execution logs
        
        # Conservative: mark as unverified unless we have test artifacts
        return False, "Test execution not verified (no artifacts provided)"
    
    def verify_status_claim(self, claim: Claim) -> Tuple[bool, Optional[str]]:
        """Verify deployment/status claim."""
        # Status claims require artifacts (deployment logs, running processes, etc.)
        # Conservative: mark as unverified unless explicit evidence provided
        
        return False, "Status claim requires deployment artifacts"
    
    def verify(self, response: str, response_id: str) -> VerificationResult:
        """
        Verify response for hallucinations.
        
        Returns verification result with hallucination rate and block decision.
        """
        # Extract claims
        claims = self.extract_claims(response)
        
        if not claims:
            # No claims = no hallucinations
            return VerificationResult(
                response_id=response_id,
                total_claims=0,
                verified_claims=0,
                unverified_claims=0,
                hallucination_rate=0.0,
                should_block=False,
                claims=[],
            )
        
        # Verify each claim
        for claim in claims:
            if claim.claim_type == "file_exists":
                verified, evidence = self.verify_file_claim(claim)
            elif claim.claim_type == "test_passed":
                verified, evidence = self.verify_test_claim(claim)
            elif claim.claim_type == "status":
                verified, evidence = self.verify_status_claim(claim)
            else:
                verified, evidence = False, "Unknown claim type"
            
            claim.verified = verified
            claim.evidence = evidence
        
        # Calculate hallucination rate
        verified_count = sum(1 for c in claims if c.verified)
        unverified_count = len(claims) - verified_count
        hallucination_rate = unverified_count / len(claims) if claims else 0.0
        
        # Block if hallucination rate exceeds threshold
        should_block = hallucination_rate > self.block_threshold
        
        result = VerificationResult(
            response_id=response_id,
            total_claims=len(claims),
            verified_claims=verified_count,
            unverified_claims=unverified_count,
            hallucination_rate=hallucination_rate,
            should_block=should_block,
            claims=claims,
        )
        
        self.verification_history.append(result)
        
        return result
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get guard statistics."""
        if not self.verification_history:
            return {
                "total_verifications": 0,
                "average_hallucination_rate": 0.0,
                "blocks": 0,
            }
        
        total = len(self.verification_history)
        total_hall_rate = sum(v.hallucination_rate for v in self.verification_history)
        blocks = sum(1 for v in self.verification_history if v.should_block)
        
        return {
            "total_verifications": total,
            "average_hallucination_rate": f"{total_hall_rate / total * 100:.1f}%",
            "blocks": blocks,
            "block_rate": f"{blocks / total * 100:.1f}%",
        }


def test_hallucination_guard():
    """Test hallucination guard with sample responses."""
    
    print("=== Hallucination Guard Test ===\n")
    
    guard = HallucinationGuard()
    
    # Test responses
    test_cases = [
        {
            "id": "resp-001",
            "response": "Created emergency_allocator.py with full implementation. File exists at aican/agents/emergency/emergency_allocator.py",
            "expected": "Should verify (file exists)",
        },
        {
            "id": "resp-002",
            "response": "Deployed to production. All 500 tests passing. System is operational.",
            "expected": "Should block (unverified claims)",
        },
    ]
    
    for test in test_cases:
        print(f"Test: {test['id']}")
        print(f"Response: {test['response'][:80]}...")
        print(f"Expected: {test['expected']}")
        print()
        
        result = guard.verify(test['response'], test['id'])
        
        print(f"Results:")
        print(f"  Total claims: {result.total_claims}")
        print(f"  Verified: {result.verified_claims}")
        print(f"  Unverified: {result.unverified_claims}")
        print(f"  Hallucination rate: {result.hallucination_rate * 100:.1f}%")
        print(f"  Should block: {result.should_block}")
        print()
        
        for claim in result.claims:
            status = "✅" if claim.verified else "❌"
            print(f"  {status} {claim.claim_text[:50]}: {claim.evidence}")
        print()
    
    # Statistics
    stats = guard.get_statistics()
    print("=== Statistics ===")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    test_hallucination_guard()

