#!/usr/bin/env python3
"""
Master TAA Orchestration Workflow - WITH REVENUE VALIDATION
============================================================

Extends the Master TAA Orchestration with H0M Revenue Loop integration,
providing end-to-end validation from agent metrics to actual revenue outcomes.

Complete Pipeline:
------------------
1. H63: Continuous Evaluation (Metrics Collection)
2. Quality Gates: H61/H62 (Placeholder)
3. TAA1st: Statistical Analysis & Autonomous PR
4. **H0M Revenue Loop: Revenue Validation & ROI Analysis** (NEW)

This workflow answers the critical question:
"Do the autonomous improvements driven by TAA actually translate to revenue increase?"

Industry Best Practices:
------------------------
✅ Salesforce: Lead-to-revenue tracking
✅ HubSpot: Revenue attribution models
✅ Stripe: MRR/ARR tracking with cohort analysis

SOP Compliance: v25.1
"""

import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# Import Master TAA Orchestration
from aican.workflows.master_taa_orchestration import (
    MasterTAAOrchestrationWorkflow,
    WorkflowExecutionResult,
)

# Import H0M Revenue Loop
from aican.validation.h0m_revenue_loop import H0MRevenueLoop

# Configure logging
logger = logging.getLogger(__name__)


class MasterTAAWithRevenueValidation(MasterTAAOrchestrationWorkflow):
    """
    Master TAA Orchestration Workflow with Revenue Validation

    Extends the base workflow to include H0M Revenue Loop validation,
    ensuring that autonomous improvements deliver measurable business value.
    """

    def __init__(self):
        """Initialize workflow with revenue validation"""
        super().__init__()
        self.revenue_loop = H0MRevenueLoop()
        logger.info("Master TAA with Revenue Validation initialized")

    async def execute(self, context: Optional[Dict[str, Any]] = None) -> WorkflowExecutionResult:
        """
        Execute the complete Master TAA workflow WITH revenue validation

        Sequence:
        1. Execute base TAA workflow (H63 → H61/H62 → TAA1st)
        2. Run H0M Revenue validation
        3. Combine results for comprehensive decision-making

        Args:
            context: Optional execution context

        Returns:
            WorkflowExecutionResult with revenue validation metrics
        """
        context = context or {}
        execution_id = context.get(
            "execution_id",
            f"exec_revenue_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"
        )

        self.logger.info(f"🚀 Starting Master TAA Workflow (WITH Revenue Validation): {execution_id}")

        # Execute base TAA workflow
        result = await super().execute(context)

        # Add revenue validation phase
        try:
            await self._execute_revenue_validation(result)
        except Exception as e:
            result.errors.append(f"Revenue validation failed: {str(e)}")
            self.logger.error(f"Revenue validation error: {e}", exc_info=True)

        return result

    async def _execute_revenue_validation(self, result: WorkflowExecutionResult):
        """
        Execute H0M Revenue Loop validation

        Validates that H59/H60 agents deliver measurable revenue impact by
        analyzing actual deal outcomes and ROI.

        Args:
            result: WorkflowExecutionResult to update with revenue metrics
        """
        self.logger.info("💰 PHASE 4: H0M Revenue Validation")

        # Get H59 revenue performance
        h59_revenue = self.revenue_loop.get_revenue_summary("H59_PRODUCT", days=30)
        result.metrics["h59_revenue_validation"] = h59_revenue

        if h59_revenue["status"] == "success":
            h59_nnp = h59_revenue["performance"]["nnp_score"]
            h59_kio = h59_revenue["performance"]["kio_action"]

            self.logger.info(
                f"✅ H59 Revenue Validation: NNP={h59_nnp:.3f}, KIO={h59_kio}, "
                f"Revenue=${h59_revenue['summary']['attributed_revenue_usd']:,.2f}"
            )

            # Compare revenue NNP with metrics NNP
            metrics_nnp = result.h63_nnp_score or 0.0
            if abs(h59_nnp - metrics_nnp) > 0.20:  # 20% discrepancy threshold
                result.warnings.append(
                    f"H59: Revenue NNP ({h59_nnp:.3f}) differs significantly from metrics NNP ({metrics_nnp:.3f})"
                )
        else:
            result.warnings.append(f"H59 revenue validation: {h59_revenue.get('message', 'Insufficient data')}")

        # Get H60 revenue performance
        h60_revenue = self.revenue_loop.get_revenue_summary("H60_SALES", days=30)
        result.metrics["h60_revenue_validation"] = h60_revenue

        if h60_revenue["status"] == "success":
            h60_nnp = h60_revenue["performance"]["nnp_score"]
            h60_kio = h60_revenue["performance"]["kio_action"]

            self.logger.info(
                f"✅ H60 Revenue Validation: NNP={h60_nnp:.3f}, KIO={h60_kio}, "
                f"Revenue=${h60_revenue['summary']['attributed_revenue_usd']:,.2f}"
            )

            # Check margin floor compliance
            margin_violations = h60_revenue["summary"]["margin_violations"]
            if margin_violations > 0:
                result.warnings.append(
                    f"H60: {margin_violations} margin floor violations (< 40%) detected"
                )
        else:
            result.warnings.append(f"H60 revenue validation: {h60_revenue.get('message', 'Insufficient data')}")

        # Combined revenue validation decision
        revenue_validation_passed = (
            h59_revenue.get("status") == "success" and
            h60_revenue.get("status") == "success" and
            h59_revenue["performance"]["kio_action"] in ["KEEP", "INTEGRATE"] and
            h60_revenue["performance"]["kio_action"] in ["KEEP", "INTEGRATE"]
        )

        result.metrics["revenue_validation_passed"] = revenue_validation_passed

        if revenue_validation_passed:
            self.logger.info("✅ Revenue validation passed - agents deliver business value")
        else:
            self.logger.warning("⚠️  Revenue validation failed - agents not delivering expected ROI")
            result.warnings.append("Revenue validation indicates agents may not be delivering expected ROI")


async def create_master_taa_with_revenue() -> MasterTAAWithRevenueValidation:
    """Factory function to create Master TAA with Revenue Validation"""
    return MasterTAAWithRevenueValidation()


# CLI execution for testing
if __name__ == "__main__":
    import sys

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    async def main():
        """Run the Master TAA Workflow with Revenue Validation"""
        workflow = await create_master_taa_with_revenue()

        context = {
            "execution_id": f"manual_revenue_exec_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}",
            "trigger_type": "manual",
        }

        result = await workflow.execute(context)

        print("\n" + "=" * 80)
        print("MASTER TAA WORKFLOW (WITH REVENUE VALIDATION) - EXECUTION RESULT")
        print("=" * 80)
        print(f"Execution ID: {result.execution_id}")
        print(f"Status: {result.status}")
        print(f"Timestamp: {result.timestamp.isoformat()}")
        print(f"H63 Evaluation: {'✅' if result.h63_evaluation_completed else '❌'}")
        print(f"H63 NNP Score: {result.h63_nnp_score:.3f}" if result.h63_nnp_score else "H63 NNP Score: N/A")
        print(f"Quality Gates: {'✅' if result.quality_gates_passed else '❌'}")
        print(f"TAA Triggered: {'✅' if result.taa_triggered else '❌'}")

        if "revenue_validation_passed" in result.metrics:
            print(f"Revenue Validation: {'✅' if result.metrics['revenue_validation_passed'] else '❌'}")

        if result.errors:
            print("\n❌ ERRORS:")
            for error in result.errors:
                print(f"  - {error}")

        if result.warnings:
            print("\n⚠️  WARNINGS:")
            for warning in result.warnings:
                print(f"  - {warning}")

        print("\n📊 METRICS:")
        import json
        print(json.dumps(result.metrics, indent=2, default=str))
        print("=" * 80)

        return result

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⚠️  Workflow interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Workflow failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
