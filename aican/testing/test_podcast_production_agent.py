import asyncio
from typing import Any, Dict

import pytest

from aican.agents.podcast_production_agent import PodcastProductionAgent
from aican.state.models import ArtifactType, create_initial_state
from aican.validation.verification import build_verification_report


@pytest.mark.asyncio
async def test_podcast_agent_produces_episode() -> None:
    state = create_initial_state(
        "wf_test", "Produce an AI Daily podcast on AI and healthcare"
    )
    state.setdefault("tasks", []).append(
        {
            "id": "task1",
            "description": "produce podcast",
            "params": {"topic": "AI and healthcare"},
        }
    )

    agent = PodcastProductionAgent()
    await agent.initialize()
    res: Dict[str, Any] = await agent.run(state)

    assert res.get("success") is True
    artifact = res.get("artifact")
    assert artifact is not None
    assert artifact["type"] == ArtifactType.DOCUMENTATION
    content = artifact["content"]
    # Basic structure checks
    for key in ("episode", "research", "outline", "script", "show_notes", "citations"):
        assert key in content
    # Citations present
    assert isinstance(content["citations"], list)
    assert len(content["citations"]) >= 1


@pytest.mark.asyncio
async def test_podcast_verification_ok() -> None:
    state = create_initial_state("wf_verify", "AI Daily: healthcare focus")
    agent = PodcastProductionAgent()
    await agent.initialize()
    res: Dict[str, Any] = await agent.run(state)
    artifact = res["artifact"]

    # Build a minimal phase-like structure used by verification
    phase_result = {
        "workflow_id": state["workflow_id"],
        "phase": "execution",
        "status": "completed",
        "duration": 0.1,
        "result": {
            "podcast": {
                "success": True,
                "episode": artifact["content"]["episode"],
                "script": artifact["content"]["script"],
                "citations": artifact["content"]["citations"],
            }
        },
        "performance_snapshot": {
            "timestamp": "2025-01-01T00:00:00",
            "system_health": "ok",
            "alerts": [],
            "metrics": {},
        },
    }
    report = build_verification_report(
        phase_result,
        min_citations=1,
        allowed_domains=["docs.aican.local", "scholar.example.com"],
    )
    assert report["schema"]["schema_ok"] is True
    assert report["citations"]["citations_ok"] is True
    assert report["fabricated_links_detected"] is False
