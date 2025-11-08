import json, subprocess, sys

def test_smoke_runs():
    proc = subprocess.run([sys.executable, "automation/langgraph/orchestrator_run.py", "mon-001"],
                          capture_output=True, text=True, check=True)
    out = json.loads(proc.stdout)
    status = out["orchestrator_status"]
    assert status["task_id"] == "mon-001"
    assert status["execution"]["status"] == "completed"
    assert status["kio"]["decision"] in ("KEEP","INTEGRATE","OMIT")

