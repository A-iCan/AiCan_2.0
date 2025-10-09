#!/usr/bin/env python3
"""
ScientistAgent v2.1 - Sample Monetizable Agent
Using EnhancedAutonomousAgent v2.1 base
No external deps required
"""
import time
import json
import random
import os
import sys
from pathlib import Path
from datetime import datetime, timezone

# Import base from same folder
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from enhanced_autonomous_agent_v2_1 import EnhancedAutonomousAgent

class ScientistAgent(EnhancedAutonomousAgent):
    """
    Sample monetizable agent for synthetic research/assessment work
    Exercises latency/memory/heartbeat monitoring
    """

    def __init__(self, name: str = "scientist_agent", root_dir: str = "~/DevAge/s23g"):
        super().__init__(name, root_dir=root_dir)
        self.out_dir = Path(root_dir).expanduser() / "artifacts" / name
        self.out_dir.mkdir(parents=True, exist_ok=True)

    def work_cycle(self):
        """
        Simulate small assessment task ~2-8ms
        Produces artifacts periodically
        """
        t0 = time.time()

        # Tiny CPU work
        _ = sum(i * i for i in range(200))

        # Produce artifact every 500 iterations
        if self.iterations % 500 == 0:
            payload = {
                "ts": datetime.now(timezone.utc).isoformat(),
                "iteration": self.iterations,
                "note": "synthetic scientist summary",
                "agent": self.name
            }
            artifact_file = self.out_dir / f"report_{self.iterations}.json"
            with open(artifact_file, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)

        # Randomized sleep to vary latency distribution
        time.sleep(random.uniform(0.000, 0.006))

if __name__ == "__main__":
    agent = ScientistAgent()
    agent.run()
