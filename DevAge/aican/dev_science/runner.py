# Minimal module to satisfy patch targets in tests (e.g., aican.dev_science.runner.*)
def noop(*args, **kwargs):
    return None

def run_experiment(*args, **kwargs):
    return {"status": "ok"}


