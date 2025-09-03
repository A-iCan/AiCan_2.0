#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime


def load_json(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text())
    except Exception:
        return None


def main():
    base = Path(".")
    honest = load_json(base / "88_test_results.json")
    ci = load_json(base / "88_test_results_ci.json")
    now = datetime.now().isoformat()

    print("=== Final 88 Validation Summary ===")
    print(f"Timestamp: {now}")
    if honest:
        print(
            f"Honest: {honest.get('passed')}/{honest.get('total_tests')} passed, "
            f"failed={honest.get('failed')} ({honest.get('actual_percentage'):.1f}%)"
        )
    else:
        print("Honest: no results found (run make test-88-final)")
    if ci:
        print(
            f"CI mode: {ci.get('passed')}/{ci.get('total_tests')} passed, "
            f"failed={ci.get('failed')} ({ci.get('actual_percentage'):.1f}%)"
        )
    else:
        print("CI mode: no results found (run make test-88-final-ci)")

    # Write HTML report for sharing
    report_dir = base / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    out = report_dir / "88_validation_report.html"

    def block(title: str, data: dict | None) -> str:
        if not data:
            return f"<h3>{title}</h3><p>No data.</p>"
        rows = "".join(
            f"<tr><td>{i+1}</td><td>{t['test']}</td><td>{t['status']}</td></tr>"
            for i, t in enumerate(data.get("test_results", [])[:50])
        )
        meta = (
            f"<p><b>Passed:</b> {data.get('passed')} / {data.get('total_tests')}"
            f" &nbsp; <b>Failed:</b> {data.get('failed')}"
            f" &nbsp; <b>Percent:</b> {data.get('actual_percentage'):.1f}%</p>"
        )
        table = f'<table border="1" cellspacing="0" cellpadding="4"><tr><th>#</th><th>Test</th><th>Status</th></tr>{rows}</table>'
        return f"<h3>{title}</h3>{meta}{table}"

    html = f"""
<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <title>88 Validation Report</title>
    <style>
      body {{ font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif; margin: 24px; }}
      h2 {{ margin-top: 0; }}
      table {{ border-collapse: collapse; margin-top: 8px; }}
      th, td {{ border: 1px solid #ddd; padding: 6px 10px; }}
      th {{ background: #f5f5f5; }}
      .note {{ color: #666; font-size: 90%; }}
    </style>
  </head>
  <body>
    <h2>Final 88 Validation Report</h2>
    <p>Generated: {now}</p>
    <p class="note">CI mode treats a few environment-dependent checks as informational. Honest mode keeps them strict.</p>
    {block('Honest (Local)', honest)}
    {block('CI Mode', ci)}
  </body>
  </html>
"""
    out.write_text(html)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
