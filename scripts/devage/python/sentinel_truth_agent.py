#!/usr/bin/env python3
"""
Sentinel Truth Agent — blocks hallucinations and unverifiable status claims.
Policy:
  - Verify listening ports against known targets.
  - Verify agent process naming (devage_agent_) if claimed.
  - Fail (exit 3) if mismatch is detected; pass (0) only when evidence exists.
"""
import os, sys, json, subprocess
import shutil
TARGET_PORTS = [3007, 9004, 9010, 9014, 8899, 8080]


def port_listening(port:int)->bool:
    # macOS lsof/netstat fallback
    if shutil.which("lsof"):
        try:
            out = subprocess.check_output(["lsof", "-nPiTCP:%d"%port, "-sTCP:LISTEN"], stderr=subprocess.DEVNULL)
            return bool(out.strip())
        except subprocess.CalledProcessError:
            return False
    try:
        out = subprocess.check_output(["netstat", "-anp", "tcp"], stderr=subprocess.DEVNULL).decode()
        return any(f".{port} " in line and "LISTEN" in line for line in out.splitlines())
    except Exception:
        return False


def count_named_agents(prefix="devage_agent_"):
    try:
        out = subprocess.check_output(["pgrep", "-fl", prefix], stderr=subprocess.DEVNULL).decode()
        return len([l for l in out.splitlines() if prefix in l])
    except subprocess.CalledProcessError:
        return 0


def main():
    issues = []
    # Ports must reflect reality (no fake "healthy" without listeners)
    for p in TARGET_PORTS:
        if not port_listening(p):
            issues.append({"port": p, "listening": False})
    # Agents naming (best practice for observability)
    agents = count_named_agents()
    # If someone claims dozens of agents, enforce naming discipline first
    claims = os.environ.get("DEVAGE_CLAIMS_JSON")
    if claims and os.path.exists(claims):
        with open(claims, "r") as f: cj = json.load(f)
        claimed_agents = int(cj.get("agents_claimed", 0))
        if claimed_agents > 0 and agents == 0:
            issues.append({"agents_naming": "missing devage_agent_ names while claims present"})
    verdict = {"ok": len(issues) == 0, "issues": issues, "agents_named": agents}
    print(json.dumps(verdict))
    sys.exit(0 if verdict["ok"] else 3)

if __name__ == "__main__":
    main()
