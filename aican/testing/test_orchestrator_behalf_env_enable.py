import asyncio

from aican.workflows.aios_orchestrator import AiOSOrchestrator, WorkflowPhase


def test_behalf_agent_runs_when_env_string_true():
    orch = AiOSOrchestrator()
    # Simulate env-substituted boolean string
    orch.config.setdefault("agents", {}).setdefault("behalf_negotiation", {})[
        "enabled"
    ] = "true"

    async def run_exec():
        wf = await orch.create_workflow("Env Enable", "No keywords present")
        res = await orch.execute_phase(wf, WorkflowPhase.EXECUTION)
        await orch.complete_workflow(wf)
        return res

    phase_result = asyncio.run(run_exec())
    assert phase_result.get("status") == "completed"
    exec_out = phase_result.get("result", {})
    bn = exec_out.get("behalf_negotiation", {})
    assert isinstance(bn, dict)
    assert bn.get("completed") is True
    assert bn.get("attempts", 0) >= 1


def test_behalf_agent_not_triggered_when_disabled_and_no_keyword():
    orch = AiOSOrchestrator()
    # Explicitly ensure disabled
    orch.config.setdefault("agents", {}).setdefault("behalf_negotiation", {})[
        "enabled"
    ] = False

    async def run_exec():
        wf = await orch.create_workflow("Disabled", "Routine development")
        res = await orch.execute_phase(wf, WorkflowPhase.EXECUTION)
        await orch.complete_workflow(wf)
        return res

    phase_result = asyncio.run(run_exec())
    assert phase_result.get("status") == "completed"
    exec_out = phase_result.get("result", {})
    # Either the key is absent or present but not completed
    bn = exec_out.get("behalf_negotiation")
    if bn is not None:
        assert not bn.get("completed", False)
