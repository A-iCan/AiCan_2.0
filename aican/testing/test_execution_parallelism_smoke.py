import asyncio
import time

import pytest


@pytest.mark.smoke
def test_execution_phase_runs_in_parallel(monkeypatch):
    from aican.workflows.aios_orchestrator import AiOSOrchestrator, WorkflowPhase

    orchestrator = AiOSOrchestrator()

    async def slow_copilot(self):
        await asyncio.sleep(0.2)
        return {"generated_files": ["a.py"], "citations": []}

    async def slow_claude(self):
        await asyncio.sleep(0.2)
        return {"solutions": ["ok"], "citations": []}

    async def slow_cursor(self):
        await asyncio.sleep(0.2)
        return {"features_implemented": ["x"], "citations": []}

    monkeypatch.setattr(AiOSOrchestrator, "_simulate_copilot_generation", slow_copilot)
    monkeypatch.setattr(AiOSOrchestrator, "_simulate_claude_thinking", slow_claude)
    monkeypatch.setattr(AiOSOrchestrator, "_simulate_cursor_development", slow_cursor)

    # Force 3-way concurrency
    orchestrator.config.setdefault("workflow", {}).setdefault("phases", {}).setdefault(
        "execution", {}
    )["concurrency"] = {"max_concurrency": 3}

    async def run():
        wf = await orchestrator.create_workflow("Parallel Exec", "smoke")
        res = await orchestrator.execute_phase(wf, WorkflowPhase.EXECUTION)
        assert res["status"] == "completed"
        out = res["result"]
        assert (
            "code_generation" in out and "problem_solving" in out and "rapid_dev" in out
        )

    asyncio.run(run())
