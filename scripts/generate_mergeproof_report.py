#!/usr/bin/env python3
"""
generate_mergeproof_report.py

Gap-tolerant renderer that:
- Reads a summary.json from the audit pipeline.
- Loads docs/MERGEPROOF_RED_FLAG_REPORT_TEMPLATE.md.
- Fills core placeholders.
- Writes a report.md for manual polish.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = REPO_ROOT / "docs" / "MERGEPROOF_RED_FLAG_REPORT_TEMPLATE.md"


def load_summary(summary_path: Path) -> dict:
    """Load summary.json from audit pipeline."""
    with summary_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def risk_level_from_score(score: float | None) -> str:
    """Map risk_score (0.0-1.0) to High/Medium/Low."""
    if score is None:
        return "Unknown"
    if score >= 0.7:
        return "High"
    if score >= 0.4:
        return "Medium"
    return "Low"


def overall_grade_from_score(score: float | None) -> str:
    """Map risk_score to letter grade (A-F)."""
    if score is None:
        return "N/A"
    # VERY rough mapping – you can refine later
    if score >= 0.85:
        return "A"
    if score >= 0.7:
        return "B"
    if score >= 0.55:
        return "C"
    if score >= 0.4:
        return "D"
    return "F"


def format_top_findings(findings: list, max_findings: int = 5) -> str:
    """
    Render Sections 4.1, 4.2, ... from a small list of findings.
    
    We intentionally keep this simple – you will manually edit the result.
    """
    lines = []
    
    for idx, f in enumerate(findings[:max_findings], start=1):
        title = f.get("title") or f.get("summary") or f"Red-Flag Finding {idx}"
        severity = (f.get("severity") or "unknown").title()
        category = f.get("category") or "Uncategorized"
        file_path = f.get("file") or "N/A"
        
        observed = f.get("details") or f.get("summary") or "Details to be filled in manually."
        risk_text = f.get("risk") or "Explain impact (outage risk, regression risk, security, etc.)."
        
        suggested_fixes = f.get("suggested_fixes") or [
            "Add manual remediation notes here."
        ]
        
        lines.append(f"### 4.{idx} {title}\n")
        lines.append(f"**Severity:** {severity}  ")
        lines.append(f"**Category:** {category}  ")
        lines.append("**Location(s):**  ")
        lines.append(f"- `{file_path}`  \n")
        
        lines.append("**What We Observed**\n")
        lines.append(observed + "\n")
        
        lines.append("**Why This Is a Red Flag**\n")
        lines.append(risk_text + "\n")
        
        lines.append("**Suggested Remediation**\n")
        for fix in suggested_fixes:
            lines.append(f"- {fix}")
        lines.append("\n---\n")
    
    if not lines:
        # Fallback if we have no findings at all
        lines.append("_No specific red-flag findings were extracted automatically. "
                     "Use this space to summarize any manual observations._\n")
    
    return "\n".join(lines)


def fill_template(template: str, summary: dict) -> str:
    """Fill template placeholders from summary data."""
    repo_name = summary.get("repo_name") or summary.get("repo_url", "UNKNOWN_REPO").split("/")[-1]
    repo_url = summary.get("repo_url", "UNKNOWN_URL")
    branch = summary.get("branch") or summary.get("branch_or_ref", "main")
    audit_date = summary.get("audit_date") or summary.get("timestamp")
    if audit_date and isinstance(audit_date, (int, float)):
        audit_date = datetime.fromtimestamp(audit_date).strftime("%Y-%m-%d")
    elif not audit_date:
        audit_date = datetime.now().strftime("%Y-%m-%d")
    
    metrics = summary.get("metrics", {}) or summary.get("summary_metrics", {}) or {}
    num_files = metrics.get("num_files") or metrics.get("files_analyzed") or "N/A"
    num_tests = metrics.get("num_tests") or metrics.get("total_tests") or "N/A"
    num_failures = metrics.get("num_failures") or metrics.get("failed_tests") or 0
    
    verdict = summary.get("verdict") or summary.get("gate_decision", {}).get("allow")
    if verdict is True:
        verdict = "ALLOW"
    elif verdict is False:
        verdict = "BLOCK"
    else:
        verdict = str(verdict).upper()
    
    score = summary.get("risk_score") or summary.get("gate_decision", {}).get("risk_score")
    risk_level = risk_level_from_score(score)
    overall_grade = overall_grade_from_score(score)
    
    findings = summary.get("findings") or []
    num_red_flags = sum(1 for f in findings if str(f.get("severity", "")).lower() == "high")
    num_medium = sum(1 for f in findings if str(f.get("severity", "")).lower() == "medium")
    num_low = sum(1 for f in findings if str(f.get("severity", "")).lower() == "low")
    
    # Very simple default strengths; you will edit manually later.
    strengths = [
        "Core application logic is structured enough to support automated analysis.",
        "Existing test suite runs under MergeProof harness.",
    ]
    
    immediate_actions = [
        "Address the top 3 red-flag findings in Section 4.",
        "Add or strengthen tests around the most complex / fragile modules.",
        "Normalize error handling and logging in the riskiest code paths.",
    ]
    
    # Top findings block
    top_findings_md = format_top_findings(findings)
    
    replacements = {
        "{REPO_NAME}": repo_name,
        "{CLIENT_NAME}": summary.get("client_name", "Client"),
        "{REPO_URL}": repo_url,
        "{BRANCH_OR_REF}": branch,
        "{AUDIT_DATE}": audit_date,
        "{AUDITOR_NAME}": summary.get("auditor_name", "MergeProof Audit"),
        "{AUDITOR_TITLE}": summary.get("auditor_title", "Engineer / Reviewer"),
        "{OVERALL_GRADE}": overall_grade,
        "{OVERALL_RISK_LEVEL}": risk_level,
        "{OVERALL_VERDICT_PARAGRAPH}": (
            f"MergeProof evaluated {repo_name} at {branch} with a verdict of `{verdict}` "
            f"and an overall risk level of **{risk_level}**. "
            "This report highlights the most critical red-flag areas and suggests next actions."
        ),
        "{STRENGTH_1}": strengths[0],
        "{STRENGTH_2}": strengths[1],
        "{STRENGTH_3}": "Additional strengths can be noted here after manual review.",
        "{STRENGTH_4_OPTIONAL}": "",
        "{STRENGTH_5_OPTIONAL}": "",
        "{CRITICAL_ISSUE_1}": "See the top red-flag findings in Section 4.",
        "{CRITICAL_ISSUE_2}": "Some tests appear fragile or low-value; they may pass while behavior regresses.",
        "{CRITICAL_ISSUE_3}": "Error handling and logging are inconsistent in a few critical paths.",
        "{CRITICAL_ISSUE_4_OPTIONAL}": "",
        "{NUM_FILES}": str(num_files),
        "{NUM_TESTS}": str(num_tests),
        "{NUM_RED_FLAGS}": str(num_red_flags),
        "{NUM_MEDIUM}": str(num_medium),
        "{NUM_LOW}": str(num_low),
        "{IMMEDIATE_ACTION_1}": immediate_actions[0],
        "{IMMEDIATE_ACTION_2}": immediate_actions[1],
        "{IMMEDIATE_ACTION_3}": immediate_actions[2],
        "{TIME_WINDOW_DESC}": "point-in-time snapshot of the repo at the specified ref",
        "{FOCUS_AREA_1}": "High-risk hotspots and brittle tests",
        "{FOCUS_AREA_2}": "Error handling and logging around critical paths",
        "{FOCUS_AREA_3_OPTIONAL}": "",
        "{OUT_OF_SCOPE_1}": "Formal penetration testing or exploit development",
        "{OUT_OF_SCOPE_2}": "Regulatory compliance assessment (e.g., HIPAA, PCI)",
        "{OUT_OF_SCOPE_3_OPTIONAL}": "",
        "{AI_COMPONENT_SCOPE}": "Not explicitly assessed, unless noted in Section 4.",
        "{ARCH_SCORE}": "N/A",
        "{ARCH_RISK}": "Not evaluated in this initial audit.",
        "{ARCH_SUMMARY}": "Focus is on concrete red-flag findings rather than architecture scoring.",
        "{CODE_SCORE}": "N/A",
        "{CODE_RISK}": "Not evaluated in this initial audit.",
        "{CODE_SUMMARY}": "Code quality observations are embedded in specific findings.",
        "{TEST_SCORE}": "N/A",
        "{TEST_RISK}": "Not evaluated in this initial audit.",
        "{TEST_SUMMARY}": "Test issues are captured in red-flag and quick-win sections.",
        "{RELIABILITY_SCORE}": "N/A",
        "{RELIABILITY_RISK}": "Not evaluated in this initial audit.",
        "{RELIABILITY_SUMMARY}": "Reliability is discussed through concrete scenarios in Section 4.",
        "{OBS_SCORE}": "N/A",
        "{OBS_RISK}": "Not evaluated in this initial audit.",
        "{OBS_SUMMARY}": "Observability comments are included as needed in findings.",
        "{LOC_TOTAL}": "N/A",
        "{TEST_COUNT_TOTAL}": str(num_tests),
        "{HOT_FILE_1}": "",
        "{HOT_FILE_1_COMPLEXITY}": "",
        "{HOT_FILE_2}": "",
        "{HOT_FILE_2_COMPLEXITY}": "",
        "{HOT_FILE_3}": "",
        "{HOT_FILE_3_COMPLEXITY}": "",
    }
    
    # First, insert the dynamic findings block
    if "{TOP_FINDINGS_BLOCK}" in template:
        template = template.replace("{TOP_FINDINGS_BLOCK}", top_findings_md)
    else:
        # If placeholder not found, append to end
        template = template + "\n\n" + top_findings_md
    
    # Now replace scalar placeholders
    for key, value in replacements.items():
        template = template.replace(key, str(value))
    
    return template


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate MergeProof Red-Flag report from summary.json")
    parser.add_argument("--summary", required=True, help="Path to summary.json")
    parser.add_argument("--output", required=True, help="Path to output report.md")
    
    args = parser.parse_args()
    
    summary_path = Path(args.summary)
    output_path = Path(args.output)
    
    if not summary_path.exists():
        print(f"[MergeProof] ERROR: Summary file not found: {summary_path}", file=sys.stderr)
        return 1
    
    if not TEMPLATE_PATH.exists():
        print(f"[MergeProof] ERROR: Template file not found: {TEMPLATE_PATH}", file=sys.stderr)
        return 1
    
    try:
        summary = load_summary(summary_path)
        template = TEMPLATE_PATH.read_text(encoding="utf-8")
        report_md = fill_template(template, summary)
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", encoding="utf-8") as f:
            f.write(report_md)
        
        print(f"[MergeProof] Report written to {output_path}")
        return 0
    except Exception as e:
        print(f"[MergeProof] ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

