import os
import shutil
import subprocess

# Only allow if a documented first‑party tool provides a supported, automatable interface

def available() -> bool:
    return bool(shutil.which("claude")) and os.environ.get("ANTHROPIC_TOOL_AUTOMATION_OK") == "true"

def ask(prompt: str) -> str:
    # Example wrapper; must comply with provider terms of service
    res = subprocess.run(["claude", "ask", prompt], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr)
    return res.stdout.strip()

