# ADSM Pre-Flight Validator (Python stub for Guardrail 1 & 2)
import subprocess

def check_repo_identity():
    """Validates that the current repo is A-iCan/AiCan_2.0."""
    try:
        url = subprocess.check_output(['git', 'remote', 'get-url', 'origin']).decode().strip()
        if "A-iCan/AiCan_2.0" not in url:
            raise EnvironmentError(f"Repo mismatch. Expected A-iCan/AiCan_2.0, found {url}")
    except Exception as e:
        raise EnvironmentError(f"Git command failed: {e}")

def check_branch_existence(branch_name):
    """Validates that the target branch exists before pushing/PRing."""
    if not branch_name:
        return
    try:
        subprocess.check_call(['git', 'rev-parse', '--verify', branch_name],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"✅ Branch {branch_name} exists.")
    except subprocess.CalledProcessError:
        raise FileNotFoundError(f"Branch '{branch_name}' does not exist locally or remotely. STOP.")

if __name__ == "__main__":
    # Example usage:
    # check_repo_identity()
    # check_branch_existence("main")
    pass
