"""
Tests for CGCoordinationAgent Orchestration Layer

Validates:
- Bus:v3 message routing
- Workflow execution (SOCIAL_CAMPAIGN_LAUNCH, LEAD_NURTURE_EMAIL, DEVAGE_EXPERIMENT_RUN)
- Agent adapter integration
- Dry-run mode safety
"""

import uuid
from aican.agents.orchestrator.cg_coordination_agent import (
    CGCoordinationAgent,
    bus_message_from_dict,
)

# --- Simple mock adapters ---

class MockSalesAgent:
    def score_lead(self, lead):
        return {"score": 0.87, "reason": "Mocked for test"}

class MockProductAgent:
    def recommend_offers(self, payload):
        return {
            "subject": "Test Offer",
            "email_body": "Here is a mocked offer.",
            "social_caption": "Mock caption",
            "social_media_url": None,
            "offers": [{"id": "offer-1"}],
        }

class MockEmailAgent:
    def send_email(self, to, subject, body, dry_run: bool = False):
        return {"to": to, "subject": subject, "dry_run": dry_run}

class MockSocialAgent:
    def __init__(self, channel_name: str):
        self.channel_name = channel_name
    def publish(self, post, dry_run: bool = False):
        return {"channel": self.channel_name, "caption": post.get("caption"), "dry_run": dry_run}

class MockExperimentAgent:
    def run_experiment(self, spec):
        return {"status": "COMPLETED", "spec": spec}

class MockNotebookClient:
    def __init__(self):
        self.events = []
    def log_event(self, event):
        self.events.append(event)


def _base_msg(task_type: str) -> dict:
    return {
        "version": "v3",
        "source": "test_suite",
        "target": "cg_coordination_agent",
        "priority": "P1",
        "idempotency_key": str(uuid.uuid4()),
        "task_type": task_type,
        "payload": {},
        "pointers": {},
    }


def test_social_campaign_launch_happy_path():
    notebook = MockNotebookClient()
    agent = CGCoordinationAgent(
        product_agent=MockProductAgent(),
        email_agent=MockEmailAgent(),
        facebook_agent=MockSocialAgent("facebook"),
        instagram_agent=MockSocialAgent("instagram"),
        notebook_client=notebook,
        dry_run=True,
    )
    msg_dict = _base_msg("SOCIAL_CAMPAIGN_LAUNCH")
    msg_dict["payload"] = {
        "lead": {"id": "lead-1", "email": "test@example.com"},
        "context": {"landing_page_url": "https://example.com"},
        "campaign_id": "cmp-123",
    }
    msg = bus_message_from_dict(msg_dict)
    result = agent.handle_bus_message(msg)
    assert result.status == "OK"
    assert result.task_type == "SOCIAL_CAMPAIGN_LAUNCH"
    assert "social_results" in result.details
    # notebook event was logged
    assert any(e["event_type"] == "SOCIAL_CAMPAIGN_LAUNCH" for e in notebook.events)


def test_lead_nurture_email_happy_path():
    notebook = MockNotebookClient()
    agent = CGCoordinationAgent(
        sales_agent=MockSalesAgent(),
        product_agent=MockProductAgent(),
        email_agent=MockEmailAgent(),
        notebook_client=notebook,
        dry_run=True,
    )
    msg_dict = _base_msg("LEAD_NURTURE_EMAIL")
    msg_dict["payload"] = {"lead": {"id": "lead-2", "email": "devapp@example.com"}, "context": {}}
    msg = bus_message_from_dict(msg_dict)
    result = agent.handle_bus_message(msg)
    assert result.status == "OK"
    assert result.task_type == "LEAD_NURTURE_EMAIL"
    assert "email_result" in result.details
    assert any(e["event_type"] == "LEAD_NURTURE_EMAIL" for e in notebook.events)


def test_devage_experiment_run_happy_path():
    notebook = MockNotebookClient()
    agent = CGCoordinationAgent(
        experiment_agent=MockExperimentAgent(),
        notebook_client=notebook,
        dry_run=True,
    )
    msg_dict = _base_msg("DEVAGE_EXPERIMENT_RUN")
    msg_dict["payload"] = {"experiment_spec": {"name": "test-exp", "variant": "A"}}
    msg = bus_message_from_dict(msg_dict)
    result = agent.handle_bus_message(msg)
    assert result.status == "OK"
    assert result.task_type == "DEVAGE_EXPERIMENT_RUN"
    assert any(e["event_type"] == "DEVAGE_EXPERIMENT_RUN" for e in notebook.events)


def test_unknown_task_type_is_skipped():
    agent = CGCoordinationAgent(dry_run=True)
    msg_dict = _base_msg("UNKNOWN_TASK_TYPE")
    msg = bus_message_from_dict(msg_dict)
    result = agent.handle_bus_message(msg)
    assert result.status == "SKIPPED"
