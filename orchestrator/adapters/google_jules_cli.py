import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict

from orchestrator.services.bus import append_task


def available() -> bool:
    return shutil.which("jules") is not None


def plan_and_execute(repo_url: str, title: str, description: str) -> Dict:
    # Construct a minimal remote session; execution happens in sandboxed runner later if needed.
    with tempfile.TemporaryDirectory() as td:
        report = Path(td) / "report.json"
        cmd = (
            f"jules remote new --repo {repo_url} "
            f"--title {title!r} --description {description!r} "
            f"--output {report}"
        )
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        return {
            "ok": res.returncode == 0,
            "stdout": res.stdout[-4000:],
            "stderr": res.stderr[-4000:],
            "report_path": str(report),
        }

