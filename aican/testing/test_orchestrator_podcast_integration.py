import pytest

from aican.workflows.aios_orchestrator import create_and_run_workflow


@pytest.mark.asyncio
async def test_orchestrator_includes_podcast_and_verifies_ok():
    result = await create_and_run_workflow(
        "AiOS Dev", "AI Daily podcast on AI and healthcare"
    )

    # Ensure execution phase exists and contains podcast section
    execution = result["phase_results"]["execution"]
    exec_result = execution["result"]
    assert "podcast" in exec_result
    podcast = exec_result["podcast"]
    assert podcast.get("success") is True
    assert isinstance(podcast.get("citations", []), list)
    assert len(podcast.get("citations", [])) >= 1

    # Orchestrator already builds verification; ensure it passed
    verification = execution.get("verification", {})
    assert verification.get("schema", {}).get("schema_ok") is True
    assert verification.get("citations", {}).get("citations_ok") is True
    assert verification.get("fabricated_links_detected") is False
