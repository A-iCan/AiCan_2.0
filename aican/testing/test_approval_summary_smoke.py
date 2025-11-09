import asyncio

import pytest


@pytest.mark.smoke
def test_approval_summary_smoke():
    from aican.workflows.aios_orchestrator import create_and_run_workflow
    from aican.monitoring.orchestrator_metrics import OrchestratorMetricsDB

    async def run():
        await create_and_run_workflow("Summary Smoke", "approval summary")
        db = OrchestratorMetricsDB()
        summary = db.approval_summary_last_n(50)
        assert isinstance(summary, dict)
        # Not asserting content since environments may be skipped if not auto_deploy
    
    asyncio.run(run())

