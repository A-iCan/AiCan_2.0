
import json, time
from pathlib import Path

class MLPPipeline:
    def __init__(self):
        self.root = Path("~/DevAge/s23g").expanduser()
        self.experiments = []
    
    def create_experiment(self, hypothesis, control, treatment):
        exp = {
            "id": f"MLP_{int(time.time())}",
            "hypothesis": hypothesis,
            "control": control,
            "treatment": treatment,
            "status": "queued"
        }
        self.experiments.append(exp)
        (self.root / "experiments" / f"{exp['id']}.json").write_text(json.dumps(exp, indent=2))
        return exp["id"]
