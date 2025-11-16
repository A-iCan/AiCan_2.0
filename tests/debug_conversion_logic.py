"""
Debug conversion logic: Investigate why ALL leads convert (even H0M 0.05).

Scientific skepticism: 100% conversion across all intent levels is implausible.
"""
import sys
import os
from datetime import datetime, timezone
import uuid

sys.path.insert(0, '/home/user/AiCan_2.0')

# Import directly
from aican.domain import models
import importlib.util

spec = importlib.util.spec_from_file_location(
    "master_taa_agent",
    "/home/user/AiCan_2.0/aican/agents/master_taa_agent.py"
)
master_taa_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(master_taa_module)

LeadRecord = models.LeadRecord
MasterTAAAgent = master_taa_module.MasterTAAAgent

print("\n" + "=" * 80)
print("DEBUGGING: Why do all leads convert?")
print("=" * 80 + "\n")

agent = MasterTAAAgent()

# Test leads with different intent levels
test_cases = [
    ("Very low-intent", 0.05, [], 0),
    ("Low-intent", 0.35, [], 2),
    ("Medium-intent", 0.65, ["PRICING_PAGE_VIEW"], 5),
    ("High-intent", 0.95, ["API_KEY_REQUEST", "PRICING_PAGE_VIEW"], 15),
]

for name, h0m_score, signals, auto_runs in test_cases:
    lead = LeadRecord(
        id=str(uuid.uuid4()),
        email=f"test_{h0m_score}@example.com",
        name=f"{name} User",
        source="test",
        created_at=datetime.now(timezone.utc),
        tags=("free",),
        metadata={
            "h0m_score": h0m_score,
            "intent_signals": signals,
            "automation_runs_count": auto_runs
        }
    )

    # Debug: Check which slot ID is determined
    slot_id = agent._determine_slot_id(lead)
    print(f"{name} (H0M {h0m_score}):")
    print(f"  Slot ID: {slot_id}")

    # Try to process
    opportunity = agent.process_lead(lead)
    print(f"  Converted: {opportunity is not None}")
    if opportunity:
        print(f"  Product: {opportunity.product_sku}, ARR: ${opportunity.estimated_value_usd}")
    print()
