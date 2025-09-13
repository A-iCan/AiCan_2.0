#!/usr/bin/env python3
"""
S² DevAge AI Evaluation Integration
===================================

This script integrates the AI Verification Harness with the DevAge pipeline,
enabling automated verification of AI-generated code before CI/CD.

This is the production integration of the DevLab prototype.
"""

import sys
import json
from pathlib import Path

# Import the verification harness from DevLab
sys.path.append(str(Path(__file__).parent.parent.parent / "labs" / "AI-Verification-Tests" / "scripts" / "eval"))

try:
    from ai_verification_harness import AIVerificationHarness
except ImportError:
    print("❌ AI Verification Harness not found in DevLab")
    print("   Run: tu devlab init 'AI-Verification-Tests' first")
    sys.exit(1)

def main():
    """CLI entry point for DevAge AI Evaluation"""
    if len(sys.argv) != 2:
        print("Usage: python scripts/devage/eval.py <artifact_path>")
        sys.exit(1)
    
    artifact_path = sys.argv[1]
    print(f"🔍 DevAge AI Evaluation - Analyzing: {artifact_path}")
    
    # Run verification harness
    harness = AIVerificationHarness(artifact_path)
    results = harness.verify_artifact()
    
    # Create DevAge-specific receipt
    devage_receipt = {
        "devage_evaluation": True,
        "integration_version": "v1.0",
        "verification_results": results,
        "ci_cd_status": "APPROVED" if results["passed"] else "BLOCKED"
    }
    
    # Save receipt for CI/CD pipeline
    receipts_dir = Path("receipts")
    receipts_dir.mkdir(exist_ok=True)
    
    receipt_file = receipts_dir / "devage-verification.json"
    receipt_file.write_text(json.dumps(devage_receipt, indent=2))
    
    print(f"📋 DevAge receipt saved: {receipt_file}")
    print(f"🎯 CI/CD Status: {devage_receipt['ci_cd_status']}")
    
    # Exit with appropriate code for pipeline
    sys.exit(0 if results["passed"] else 1)

if __name__ == "__main__":
    main()