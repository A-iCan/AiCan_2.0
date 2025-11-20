import subprocess
import sys
from pathlib import Path


def test_agent_platform_validator_succeeds():
    repo_root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "scripts/agent_platform_validate.py"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    stdout = result.stdout + "\n" + result.stderr
    assert result.returncode == 0, stdout
    assert "validated" in stdout.lower()
