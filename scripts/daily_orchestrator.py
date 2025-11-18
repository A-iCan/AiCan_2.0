#!/usr/bin/env python3
"""
daily_orchestrator.py

Manages CU/CC resources based on the EV ranking and Scientific Pruner results.
This is the "Agent Manager" that unifies 400 CC Async and 4 CU Sessions.
"""

import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime

GENERATED_DIR = Path("DevAge/monetization/_generated")
BUS_SCRIPT = Path("/Users/nguythe/DevAge/bus/cc_bus_append.sh")


def run_cmd(cmd: str, capture_output: bool = True) -> tuple[int, str, str]:
    """Run shell command and return (exit_code, stdout, stderr)."""
    try:
        res = subprocess.run(
            cmd,
            shell=True,
            capture_output=capture_output,
            text=True,
            timeout=300  # 5 minute timeout
        )
        return res.returncode, res.stdout, res.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "Command timed out after 5 minutes"
    except Exception as e:
        return 1, "", str(e)


def post_directive_to_bus(directive_body: str, correlation_id: str = "daily-orchestration") -> bool:
    """Post directive to Team Bus using cc_bus_append.sh."""
    if not BUS_SCRIPT.exists():
        print(f"[WARNING] Bus script not found: {BUS_SCRIPT}", file=sys.stderr)
        print("[INFO] Directive would be:", file=sys.stderr)
        print(directive_body, file=sys.stderr)
        return False
    
    # Build JSON message
    ts = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    message = {
        "schema": "v3",
        "kind": "DIRECTIVE",
        "from": "GG",
        "role": "Lead-Strategist",
        "to": ["CU", "CC", "ALL"],
        "priority": "P0",
        "idempotency_key": f"gg-daily-orchestration-{datetime.utcnow().strftime('%Y%m%d')}",
        "correlation_id": correlation_id,
        "ts": ts,
        "summary": "DAILY ORCHESTRATION: AI Agent Resource Allocation (MergeProof P0)",
        "body": directive_body,
        "pointers": {
            "dashboard": "DevAge/monetization/_generated/dashboard.html",
            "plan": "DevAge/monetization/_generated/sprint_plan_*.json",
            "log": "DevAge/monetization/_generated/monetization_log_*.csv"
        }
    }
    
    # Convert to JSON string and escape for shell
    import shlex
    json_str = json.dumps(message)
    cmd = f"{BUS_SCRIPT} {shlex.quote(json_str)}"
    
    code, out, err = run_cmd(cmd)
    if code == 0:
        print("✅ [DIRECTIVE] Posted to Team Bus")
        return True
    else:
        print(f"[ERROR] Failed to post directive: {err}", file=sys.stderr)
        print(f"[INFO] Directive content:\n{directive_body}", file=sys.stderr)
        return False


def generate_directive() -> str:
    """Generate Team Bus directive based on latest plan."""
    # Find latest plan
    plan_files = sorted(GENERATED_DIR.glob("monetization_plan_*.json"), reverse=True)
    if not plan_files:
        plan_files = sorted(GENERATED_DIR.glob("sprint_plan_*.json"), reverse=True)
    
    if not plan_files:
        return """**FATAL: No recent scientific plan found.**

CU sessions must run `python scripts/monetization_sprint.py` first to generate the ranked plan.

**IMMEDIATE ACTION:**
1. CU 1: Run `python scripts/monetization_sprint.py`
2. CU 2: Verify plan JSON exists in `DevAge/monetization/_generated/`
3. CU 3: Review dashboard at `DevAge/monetization/_generated/dashboard.html`
"""

    plan_path = plan_files[0]
    print(f"[INFO] Loading plan from: {plan_path.name}")
    
    try:
        with plan_path.open() as f:
            plan_data = json.load(f)
    except Exception as e:
        return f"**ERROR:** Failed to load plan JSON: {e}"

    # Get top tasks
    ranked = plan_data.get('ranking_by_ev_per_hour', [])
    if not ranked:
        ranked = plan_data.get('experiments_ranked', [])
    
    if not ranked:
        return "**ERROR:** No ranking data found in plan."

    top_3 = ranked[:3]
    top_tasks_markdown = "\n".join([
        f"  {idx}. **{t.get('channel', 'N/A')}** (EV/hr: ${t.get('ev_per_hour', 0):,.2f})\n     - {t.get('description', '')[:80]}..."
        for idx, t in enumerate(top_3, 1)
    ])

    # Get summary stats
    summary = plan_data.get('summary', {})
    p0_count = summary.get('p0_count', 0)
    top_ev = summary.get('top_ev_per_hour', 0)

    directive = f"""## STATUS/DIRECTIVE: AI AGENT RESOURCE ALLOCATION (MERGEPROOF P0)

**ACTOR:** GG (Lead Strategist)  
**TIMESTAMP:** {datetime.utcnow().isoformat()}Z  
**PLAN ID:** {plan_data.get('plan_id', 'N/A')}

---

### 📊 CURRENT STATUS

- **P0 Experiments:** {p0_count}
- **Top EV/Hour:** ${top_ev:,.2f}
- **Dashboard:** `DevAge/monetization/_generated/dashboard.html`

---

### 🎯 P0 FOCUS (CU 1, CU 2): Execute Highest EV Tasks

**Top 3 Tasks (Immediate Execution):**

{top_tasks_markdown}

**ACTION REQUIRED:**
- CU 1 and CU 2 must execute these P0 client acquisition tasks
- Log all outcomes using `scripts/log_outcome.py`
- Report completion by 08:00 PST tomorrow

---

### 🔧 P1 SYSTEM MAINTENANCE (CU 3, CU 4, CC Async Pool)

**CU 3 (Research):**
- Review Dashboard HTML and log files
- Draft follow-up email templates for top 2 channels
- Analyze conversion rates from logged outcomes

**CU 4 (DevOps):**
- Run `python scripts/scientific_pruner.py --auto-merge --auto-close` to clean backlog
- Verify Scientific Gate CI is passing
- Monitor dashboard for new outcomes

**CC Async Pool (400 Units):**
- **50 units:** Continuous lint/test runs on `main` (regression guardrail)
- **350 units:** Draft proposal skeletons for top 2 EV channels
- **Allocation:** Prioritize channels with highest EV/hour

---

### 📝 NEXT ACTIONS

1. **CU 1 & CU 2:** Execute top 3 experiments, log outcomes
2. **CU 3:** Generate follow-up templates
3. **CU 4:** Run scientific pruner, verify CI
4. **CC Async:** Continuous testing + proposal drafting

**Success Criteria:**
- Top 3 experiments executed and logged
- Dashboard updated with real outcomes
- Backlog pruned (passing PRs merged, failing PRs closed)
- Zero regressions on `main`

---

**Generated by:** `scripts/daily_orchestrator.py`  
**Next Run:** Tomorrow 06:00 PST
"""

    return directive


def run_scientific_pruner(limit: int = 20) -> tuple[bool, str]:
    """Run scientific pruner to clean backlog."""
    pruner_path = Path("scripts/scientific_pruner.py")
    if not pruner_path.exists():
        print("[WARNING] scientific_pruner.py not found, skipping backlog cleanup")
        return False, "Pruner script not found"
    
    print("--- Running Scientific Pruner for Backlog Management ---")
    cmd = f"python scripts/scientific_pruner.py --auto-merge --auto-close --limit {limit}"
    code, out, err = run_cmd(cmd)
    
    if code == 0:
        print("✅ Scientific Pruner completed successfully")
        return True, out
    else:
        print(f"[WARNING] Scientific Pruner exited with code {code}")
        print(f"Output: {out}")
        print(f"Error: {err}")
        return False, err


def run_daily_workflow() -> int:
    """Execute the complete daily orchestration workflow."""
    print("=" * 80)
    print("🚀 MERGEPROOF DAILY ORCHESTRATION WORKFLOW")
    print("=" * 80)
    print()

    # Step 1: Run Scientific Pruner (optional, may fail if GitHub API not configured)
    print("[1/3] Running Scientific Pruner...")
    pruner_success, pruner_output = run_scientific_pruner(limit=20)
    if not pruner_success:
        print("[INFO] Pruner skipped or failed (this is OK if GitHub API not configured)")
    print()

    # Step 2: Generate Dashboard
    print("[2/3] Generating Unified Monitoring Dashboard...")
    code, out, err = run_cmd("python scripts/monetization_dashboard.py")
    if code == 0:
        print("✅ Dashboard generated successfully")
    else:
        print(f"[ERROR] Dashboard generation failed: {err}", file=sys.stderr)
    print()

    # Step 3: Generate and Post Directive
    print("[3/3] Generating and Posting Team Bus Directive...")
    directive = generate_directive()
    success = post_directive_to_bus(directive, correlation_id="daily-orchestration")
    
    if success:
        print("✅ Daily orchestration complete")
        return 0
    else:
        print("[WARNING] Directive posting failed, but workflow completed")
        print("\n--- DIRECTIVE CONTENT ---")
        print(directive)
        return 1


if __name__ == "__main__":
    sys.exit(run_daily_workflow())

