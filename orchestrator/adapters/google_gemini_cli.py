import shutil
import subprocess

def available() -> bool:
    return shutil.which("gemini") is not None

def ask(prompt: str) -> str:
    res = subprocess.run(["gemini", "prompt", prompt], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr)
    return res.stdout.strip()

