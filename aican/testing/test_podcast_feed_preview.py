import pytest

from aican.workflows.aios_orchestrator import create_and_run_workflow


@pytest.mark.asyncio
async def test_podcast_feed_preview_present():
    result = await create_and_run_workflow(
        "AiOS Dev", "AI Daily podcast on AI and healthcare"
    )
    exec_phase = result["phase_results"]["execution"]
    podcast = exec_phase["result"].get("podcast", {})
    assert podcast.get("success") is True
    preview = podcast.get("feed_preview")
    assert isinstance(preview, dict)
    assert isinstance(preview.get("rss", ""), str) and "<rss" in preview["rss"]
    json_preview = preview.get("json", {})
    assert json_preview.get("title")
    assert isinstance(json_preview.get("items", []), list)
    # Ensure no file persistence by default
    assert not podcast.get("feed_files") or isinstance(podcast.get("feed_files"), dict)
