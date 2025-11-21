#!/usr/bin/env python3
"""
monetization_autopilot.py

MergeProof Monetization Autopilot:
A thin orchestrator that runs the existing monetization tools in a
single daily pipeline.

Stages (all best-effort, fail-soft per stage):

  0. ENV CHECKS
     - Ensure we are at repo root
     - Ensure DevAge/monetization/_generated exists

  1. CONFIG
     - scripts/check_monetization_config.py

  2. PLAN
     - scripts/monetization_sprint.py
     - Saves PLAN_<date>.md under DevAge/monetization/_generated

  3. MEASURE & COMPILE
     - scripts/measure_monetization_experiments.py
     - scripts/compile_monetization_results.py
     - scripts/verify_monetization_metrics.py

  4. DASHBOARD
     - scripts/monetization_dashboard.py

Each stage runs as a subprocess with capture_output=True, so this
file does not depend on internal APIs of those scripts. If one script
fails, we log it and keep going, unless it's explicitly marked as critical.

Usage (from repo root):

    python3 scripts/monetization_autopilot.py

You can schedule this via macOS launchd or cron as a daily job.
"""

import argparse
import datetime as dt
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
GENERATED_DIR = ROOT / "DevAge" / "monetization" / "_generated"


@dataclass
class StageResult:
    name: str
    cmd: List[str]
    critical: bool
    exit_code: int
    stdout: str
    stderr: str


def run_cmd(name: str, cmd: List[str], *, critical: bool) -> StageResult:
    """Run one stage command and capture its output."""
    print(f"\n=== ▶ Stage {name}: {' '.join(cmd)} ===\n")
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as e:
        # Most likely Python or script path issue
        print(f"❌ Failed to run stage {name}: {e}", file=sys.stderr)
        return StageResult(
            name=name,
            cmd=cmd,
            critical=critical,
            exit_code=127,
            stdout="",
            stderr=str(e),
        )

    if proc.stdout:
        print(proc.stdout)

    if proc.returncode != 0:
        print(
            f"❌ Stage {name} exited with code {proc.returncode}",
            file=sys.stderr,
        )
        if proc.stderr:
            print("[stderr]", file=sys.stderr)
            print(proc.stderr, file=sys.stderr)
    else:
        print(f"✅ Stage {name} completed (exit code 0)")

    return StageResult(
        name=name,
        cmd=cmd,
        critical=critical,
        exit_code=proc.returncode,
        stdout=proc.stdout or "",
        stderr=proc.stderr or "",
    )


def ensure_generated_dir() -> None:
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)


def today_str() -> str:
    return dt.datetime.now().strftime("%Y%m%d")


def write_markdown(path: Path, title: str, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        f.write(f"# {title}\n\n")
        f.write(body)


def stage_plan(result: StageResult) -> Optional[Path]:
    """
    Write PLAN_<date>.md from the stdout of monetization_sprint.py.
    If the stage failed, we still write a file so you can inspect logs.
    """
    ensure_generated_dir()
    plan_path = GENERATED_DIR / f"PLAN_{today_str()}.md"

    content_lines = []
    content_lines.append(
        "Source: `scripts/monetization_sprint.py` (MergeProof Monetization Sprint)"
    )
    content_lines.append("")
    content_lines.append(f"Exit code: {result.exit_code}")
    content_lines.append("")

    if result.exit_code != 0:
        content_lines.append("⚠️ Stage failed. See stderr below.")
        content_lines.append("")
        if result.stderr:
            content_lines.append("```stderr")
            content_lines.append(result.stderr.rstrip())
            content_lines.append("```")
    else:
        content_lines.append("## Raw Sprint Output")
        content_lines.append("")

        if result.stdout:
            content_lines.append("```text")
            content_lines.append(result.stdout.rstrip())
            content_lines.append("```")
        else:
            content_lines.append("_No stdout captured from monetization_sprint.py_")

    write_markdown(plan_path, f"Monetization Plan – {today_str()}", "\n".join(content_lines))
    print(f"📝 Plan written to: {plan_path}")
    return plan_path


def stage_summary(results: List[StageResult]) -> Path:
    """
    Summarize all stages into a single DAILY_SUMMARY_<date>.md file.
    """
    ensure_generated_dir()
    summary_path = GENERATED_DIR / f"DAILY_SUMMARY_{today_str()}.md"

    lines: List[str] = []
    lines.append("Source: `scripts/monetization_autopilot.py` (MergeProof Autopilot)")
    lines.append("")
    lines.append("## Stage Status\n")

    for r in results:
        status = "OK" if r.exit_code == 0 else f"FAIL ({r.exit_code})"
        crit = "critical" if r.critical else "non-critical"
        lines.append(f"- **{r.name}** – {status} [{crit}]")

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Stage Logs")
    lines.append("")

    for r in results:
        lines.append(f"### {r.name}")
        lines.append("")
        lines.append(f"- Command: `{ ' '.join(r.cmd) }`")
        lines.append(f"- Exit code: `{r.exit_code}`")
        lines.append(f"- Critical: `{r.critical}`")
        lines.append("")

        if r.stdout:
            lines.append("#### stdout")
            lines.append("```text")
            lines.append(r.stdout.rstrip())
            lines.append("```")
            lines.append("")

        if r.stderr:
            lines.append("#### stderr")
            lines.append("```text")
            lines.append(r.stderr.rstrip())
            lines.append("```")
            lines.append("")

    write_markdown(summary_path, f"Monetization Daily Summary – {today_str()}", "\n".join(lines))
    print(f"🧾 Daily summary written to: {summary_path}")
    return summary_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="MergeProof Monetization Autopilot – orchestrate monetization tools."
    )
    parser.add_argument(
        "--python-bin",
        default=sys.executable,
        help="Python interpreter to use when invoking scripts "
             "(default: current interpreter).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Ensure we are at repo root
    os.chdir(ROOT)

    stages: List[StageResult] = []

    # 0) ENV: noop for now but could be extended later
    print(f"Repo root: {ROOT}")

    # 1) CONFIG
    config_script = SCRIPTS_DIR / "check_monetization_config.py"
    if config_script.exists():
        stages.append(
            run_cmd(
                "CONFIG",
                [args.python_bin, str(config_script)],
                critical=True,
            )
        )
        if stages[-1].critical and stages[-1].exit_code != 0:
            # If config is broken, we stop here; everything else is suspect.
            stage_summary(stages)
            sys.exit(1)
    else:
        print("⚠️ scripts/check_monetization_config.py not found – skipping CONFIG stage.")

    # 2) PLAN
    sprint_script = SCRIPTS_DIR / "monetization_sprint.py"
    plan_result: Optional[StageResult] = None
    if sprint_script.exists():
        plan_result = run_cmd(
            "PLAN",
            [args.python_bin, str(sprint_script)],
            critical=False,
        )
        stages.append(plan_result)
        stage_plan(plan_result)
    else:
        print("⚠️ scripts/monetization_sprint.py not found – skipping PLAN stage.")

    # 3) MEASURE & COMPILE
    measure_script = SCRIPTS_DIR / "measure_monetization_experiments.py"
    if measure_script.exists():
        stages.append(
            run_cmd(
                "MEASURE",
                [args.python_bin, str(measure_script)],
                critical=False,
            )
        )
    else:
        print("⚠️ scripts/measure_monetization_experiments.py not found – skipping MEASURE stage.")

    compile_script = SCRIPTS_DIR / "compile_monetization_results.py"
    if compile_script.exists():
        stages.append(
            run_cmd(
                "COMPILE_RESULTS",
                [args.python_bin, str(compile_script)],
                critical=False,
            )
        )
    else:
        print("⚠️ scripts/compile_monetization_results.py not found – skipping COMPILE_RESULTS stage.")

    verify_script = SCRIPTS_DIR / "verify_monetization_metrics.py"
    if verify_script.exists():
        stages.append(
            run_cmd(
                "VERIFY_METRICS",
                [args.python_bin, str(verify_script)],
                critical=False,
            )
        )
    else:
        print("⚠️ scripts/verify_monetization_metrics.py not found – skipping VERIFY_METRICS stage.")

    # 4) DASHBOARD
    dashboard_script = SCRIPTS_DIR / "monetization_dashboard.py"
    if dashboard_script.exists():
        stages.append(
            run_cmd(
                "DASHBOARD",
                [args.python_bin, str(dashboard_script)],
                critical=False,
            )
        )
    else:
        print("⚠️ scripts/monetization_dashboard.py not found – skipping DASHBOARD stage.")

    # Final summary
    stage_summary(stages)


if __name__ == "__main__":
    main()
