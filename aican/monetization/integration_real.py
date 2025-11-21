#!/usr/bin/env python3
"""
Real integration layer - connects evaluator → offer bridge → error handling.
No demo mode, all real execution paths.
"""

import json
from typing import Dict, Optional
from datetime import datetime

from aican.monetization.mergeproof_evaluator_real import MergeProofRealEvaluator
from aican.monetization.offer_bridge_real import OfferSlotBridge
from aican.monetization.error_handling_real import (
    EvaluationError,
    OfferGenerationError,
    ErrorHandler,
    ErrorSeverity,
    fail_fast
)


class MergeProofPipeline:
    """Complete MergeProof pipeline: evaluate → generate offer → handle errors."""
    
    def __init__(self):
        self.evaluator = MergeProofRealEvaluator()
        self.bridge = OfferSlotBridge()
        self.error_handler = ErrorHandler()
        self.execution_log = []
    
    @fail_fast
    def process_audit(
        self,
        page_title: str,
        page_url: str,
        lh_scores: Dict[str, float],
        baseline: Optional[Dict] = None,
        customer_email: Optional[str] = None
    ) -> Dict:
        """
        Process complete audit: evaluate → offer → return results.
        All errors are exposed (no demo mode fallback).
        """
        
        execution = {
            "timestamp": datetime.now().isoformat(),
            "page_title": page_title,
            "page_url": page_url,
            "steps": []
        }
        
        try:
            # Step 1: Evaluate
            step1 = {
                "step": "evaluation",
                "status": "starting"
            }
            execution["steps"].append(step1)
            
            evaluation = self.evaluator.evaluate_dashboard_quality(
                page_title=page_title,
                page_url=page_url,
                lh_scores=lh_scores,
                baseline=baseline
            )
            
            step1["status"] = "completed"
            step1["result"] = evaluation
            
            # Step 2: Generate Offer
            step2 = {
                "step": "offer_generation",
                "status": "starting"
            }
            execution["steps"].append(step2)
            
            offer = self.bridge.create_offer(evaluation)
            
            step2["status"] = "completed"
            step2["result"] = offer
            
            # Step 3: Estimate ROI
            step3 = {
                "step": "roi_estimation",
                "status": "starting"
            }
            execution["steps"].append(step3)
            
            # Estimate 15% improvement
            roi = self.bridge.estimate_roi(
                original_score=evaluation["overall_score"],
                improvement_percent=15
            )
            
            step3["status"] = "completed"
            step3["result"] = roi
            
            # Final result
            execution["status"] = "completed"
            execution["result"] = {
                "evaluation": evaluation,
                "offer": offer,
                "estimated_roi": roi,
                "next_steps": [
                    "Review evaluation results",
                    "Select standard or rush option",
                    "Schedule consultation call",
                    "Approve audit scope"
                ]
            }
            
            self.execution_log.append(execution)
            return execution
            
        except EvaluationError as e:
            # Evaluation failed - log and expose
            execution["status"] = "failed"
            execution["error"] = self.error_handler.handle_error(e)
            self.execution_log.append(execution)
            raise
        
        except OfferGenerationError as e:
            # Offer generation failed - log and expose
            execution["status"] = "failed"
            execution["error"] = self.error_handler.handle_error(e)
            self.execution_log.append(execution)
            raise
        
        except Exception as e:
            # Any other error - expose clearly
            error = EvaluationError(
                message=f"Unexpected error during audit: {str(e)}",
                severity=ErrorSeverity.HIGH
            )
            execution["status"] = "failed"
            execution["error"] = self.error_handler.handle_error(error)
            self.execution_log.append(execution)
            raise
    
    def get_execution_history(self) -> list:
        """Get all executed audits."""
        return self.execution_log
    
    def get_system_health(self) -> Dict:
        """Get current system health status."""
        error_report = self.error_handler.get_error_report()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "audits_completed": len([e for e in self.execution_log if e["status"] == "completed"]),
            "audits_failed": len([e for e in self.execution_log if e["status"] == "failed"]),
            "error_report": error_report,
            "system_status": "operational" if error_report["health_status"] == "healthy" else "degraded"
        }


if __name__ == "__main__":
    pipeline = MergeProofPipeline()
    
    # Test 1: Successful audit
    print("TEST 1: Successful audit")
    result = pipeline.process_audit(
        page_title="Example Dashboard",
        page_url="https://example.com",
        lh_scores={
            "performance": 72,
            "accessibility": 85,
            "best_practices": 88,
            "seo": 79
        }
    )
    print(f"Status: {result['status']}")
    print(f"Offer ID: {result['result']['offer']['offer_id']}")
    
    # Test 2: Regression detection
    print("\nTEST 2: With regression detection")
    result2 = pipeline.process_audit(
        page_title="Regression Test",
        page_url="https://example.com/test",
        lh_scores={
            "performance": 65,
            "accessibility": 92,
            "best_practices": 75,
            "seo": 78
        },
        baseline={
            "performance": 85,
            "accessibility": 90,
            "best_practices": 85,
            "seo": 80
        }
    )
    print(f"Status: {result2['status']}")
    print(f"Regressions detected: {len(result2['result']['evaluation']['regressions'])}")
    
    # Get health status
    print("\nSYSTEM HEALTH:")
    health = pipeline.get_system_health()
    print(json.dumps(health, indent=2))
