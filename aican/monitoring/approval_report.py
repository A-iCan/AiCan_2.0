"""Generate a compact HTML report for recent approval events.

Produces a simple static table with correlated latest phase info for triage.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List
from datetime import datetime, timezone
import json

from aican.monitoring.orchestrator_metrics import OrchestratorMetricsDB


def _html_escape(s: Any) -> str:
    return (
        ("" if s is None else str(s))
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _generate_html_from_events(events: List[Dict[str, Any]]) -> str:
    generated_at = datetime.now(timezone.utc).isoformat()
    # Build a small machine-readable payload
    payload = {
        "generated_at": generated_at,
        "count": len(events),
        "events": events,
    }
    rows = []
    for ev in events:
        lp = ev.get("latest_phase", {}) or {}
        rows.append(
            f"<tr>"
            f"<td>{_html_escape(ev.get('timestamp'))}</td>"
            f"<td>{_html_escape(ev.get('workflow_id'))}</td>"
            f"<td>{_html_escape(ev.get('environment'))}</td>"
            f"<td>{_html_escape(ev.get('status'))}</td>"
            f"<td>{_html_escape(ev.get('approved'))}</td>"
            f"<td>{_html_escape(ev.get('escalated'))}</td>"
            f"<td>{_html_escape(ev.get('approved_by'))}</td>"
            f"<td>{_html_escape(lp.get('phase'))}</td>"
            f"<td>{_html_escape(lp.get('status'))}</td>"
            f"<td>{_html_escape(lp.get('duration'))}</td>"
            f"</tr>"
        )
    table = (
        "<table>"
        "<thead><tr>"
        "<th>When</th><th>Workflow</th><th>Env</th><th>Approval</th>"
        "<th>Approved</th><th>Escalated</th><th>Approved By</th>"
        "<th>Latest Phase</th><th>Phase Status</th><th>Duration(s)</th>"
        "</tr></thead>"
        f"<tbody>{''.join(rows)}</tbody>"
        "</table>"
    )
    styles = """
    <style>
      body { font-family: system-ui, -apple-system, Segoe UI, Roboto, Arial; margin: 20px; color: #222; }
      h1 { font-size: 20px; margin: 0 0 4px 0; }
      .timestamp { color: #666; font-size: 12px; margin-bottom: 12px; }
      table { border-collapse: collapse; width: 100%; }
      th, td { border: 1px solid #ddd; padding: 6px 8px; font-size: 12px; }
      th { background: #f5f5f5; text-align: left; }
      tr:nth-child(even) { background: #fafafa; }
    </style>
    """
    controls = (
        "<div style='margin:8px 0;'>"
        "<label>Environment: <select id='envFilter'><option value=''>All</option></select></label>\n"
        "<label style='margin-left:12px;'>Status: <select id='statusFilter'>"
        "<option value=''>All</option><option value='approved'>approved</option>"
        "<option value='denied'>denied</option><option value='escalated_to_user'>escalated_to_user</option>"
        "</select></label>"
        "</div>"
    )
    script = """
    <script>
      (function(){
        const payloadEl = document.getElementById('approval_report_payload');
        if (!payloadEl) return;
        const data = JSON.parse(payloadEl.textContent || '{}');
        const envSet = new Set((data.events || []).map(e => e.environment).filter(Boolean));
        const envSel = document.getElementById('envFilter');
        for (const env of Array.from(envSet).sort()) {
          const opt = document.createElement('option');
          opt.value = env; opt.textContent = env; envSel.appendChild(opt);
        }
        const statusSel = document.getElementById('statusFilter');
        function applyFilters(){
          const envVal = envSel.value;
          const statusVal = statusSel.value;
          const rows = document.querySelectorAll('table tbody tr');
          rows.forEach((tr) => {
            const tds = tr.querySelectorAll('td');
            const env = tds[2]?.textContent || '';
            const status = tds[3]?.textContent || '';
            let show = true;
            if (envVal && env !== envVal) show = false;
            if (statusVal && status !== statusVal) show = false;
            tr.style.display = show ? '' : 'none';
          });
        }
        envSel.addEventListener('change', applyFilters);
        statusSel.addEventListener('change', applyFilters);
      })();
    </script>
    """
    html = (
        "<html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>Recent Approvals</title>"
        f"{styles}</head><body>"
        "<h1>Recent Approvals (with latest phase)</h1>"
        f"<div class='timestamp'>Generated at {generated_at}</div>"
        f"{controls}"
        f"{table}"
        f"<script type='application/json' id='approval_report_payload'>{json.dumps(payload, ensure_ascii=False)}</script>"
        f"{script}"
        "</body></html>"
    )
    return html


def generate_recent_approvals_html(db: OrchestratorMetricsDB, last_n: int = 50) -> str:
    events: List[Dict[str, Any]] = db.recent_approvals_with_phase(last_n=last_n)
    return _generate_html_from_events(events)


def write_recent_approvals_html(
    output_path: str = "reports/approval_report.html", last_n: int = 50
) -> str:
    db = OrchestratorMetricsDB()
    html = generate_recent_approvals_html(db, last_n=last_n)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return str(out)


def write_recent_approvals_html_for_env(
    output_path: str, last_n: int, env: str, status: str | None = None
) -> str:
    db = OrchestratorMetricsDB()
    events = [
        e
        for e in db.recent_approvals_with_phase(last_n=last_n)
        if e.get("environment") == env and (status is None or e.get("status") == status)
    ]
    html = _generate_html_from_events(events)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return str(out)
