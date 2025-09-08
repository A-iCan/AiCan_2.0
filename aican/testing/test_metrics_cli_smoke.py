import asyncio

import pytest


@pytest.mark.smoke
def test_metrics_cli_builders():
    from aican.monitoring.metrics_cli import (
        build_approval_summary_text,
        build_phase_summary_text,
    )
    from aican.monitoring.orchestrator_metrics import OrchestratorMetricsDB
    from aican.workflows.aios_orchestrator import create_and_run_workflow

    async def run():
        await create_and_run_workflow("CLI Smoke", "metrics")
        db = OrchestratorMetricsDB()
        phase_txt = build_phase_summary_text(db, 10)
        appr_txt = build_approval_summary_text(db, 10)
        assert isinstance(phase_txt, str) and len(phase_txt) > 0
        assert isinstance(appr_txt, str) and len(appr_txt) > 0

    asyncio.run(run())
