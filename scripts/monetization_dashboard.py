#!/usr/bin/env python3
"""
monetization_dashboard.py

Builds a simple HTML dashboard from the latest ranked plan JSON and CSV logs.
This becomes the System Status SSOT (Single Source of Truth) for all agents.
"""

import json
import sys
from pathlib import Path
from datetime import datetime

try:
    import pandas as pd
except ImportError:
    print("[ERROR] pandas not installed. Run: pip install pandas", file=sys.stderr)
    sys.exit(1)

GENERATED_DIR = Path("DevAge/monetization/_generated")


def generate_dashboard():
    """Generate HTML dashboard from latest plan and log data."""
    # Find latest plan JSON
    plan_files = sorted(GENERATED_DIR.glob("monetization_plan_*.json"), reverse=True)
    if not plan_files:
        plan_files = sorted(GENERATED_DIR.glob("sprint_plan_*.json"), reverse=True)
    
    if not plan_files:
        print("[ERROR] No recent monetization plan JSON found.")
        print(f"[INFO] Expected files in: {GENERATED_DIR}")
        return False

    plan_path = plan_files[0]
    print(f"[INFO] Loading plan from: {plan_path.name}")
    
    try:
        with plan_path.open() as f:
            plan_data = json.load(f)
    except Exception as e:
        print(f"[ERROR] Failed to load plan JSON: {e}", file=sys.stderr)
        return False

    # Load ranking data
    ranked_experiments = plan_data.get('ranking_by_ev_per_hour', [])
    if not ranked_experiments:
        ranked_experiments = plan_data.get('experiments_ranked', [])
    
    if not ranked_experiments:
        print("[ERROR] No ranking data found in plan JSON", file=sys.stderr)
        return False

    # Build ranked table HTML
    ranked_rows = []
    for idx, exp in enumerate(ranked_experiments[:10], 1):  # Top 10
        ranked_rows.append(f"""
        <tr>
            <td>{idx}</td>
            <td>{exp.get('id', 'N/A')}</td>
            <td>{exp.get('channel', 'N/A')}</td>
            <td>{exp.get('time_cost_hours', 0):.1f}</td>
            <td>${exp.get('expected_revenue', 0):,.2f}</td>
            <td><strong>${exp.get('ev_per_hour', 0):,.2f}</strong></td>
        </tr>
        """)
    
    ranked_html = f"""
    <table>
        <thead>
            <tr>
                <th>Rank</th>
                <th>Experiment ID</th>
                <th>Channel</th>
                <th>Time (hrs)</th>
                <th>Expected Revenue</th>
                <th>EV/Hour</th>
            </tr>
        </thead>
        <tbody>
            {''.join(ranked_rows)}
        </tbody>
    </table>
    """

    # Load outcome data from CSV
    log_files = sorted(GENERATED_DIR.glob("monetization_log_*.csv"), reverse=True)
    outcome_html = "<p>No outcome data logged yet. Execute P0 tasks!</p>"
    log_source = "N/A"
    
    if log_files:
        try:
            df_outcomes = pd.read_csv(log_files[0])
            log_source = log_files[0].name
            
            if not df_outcomes.empty:
                # Summary by experiment
                summary = df_outcomes.groupby('experiment_id').agg({
                    'deals_closed': 'sum',
                    'revenue_realized': 'sum',
                    'time_spent_hours': 'sum'
                }).reset_index()
                summary.columns = ['Experiment ID', 'Total Deals', 'Total Revenue ($)', 'Total Time (hrs)']
                
                outcome_html = summary.to_html(index=False, classes='outcome-table')
                
                # Add recent activity
                recent = df_outcomes.tail(5)[['date', 'experiment_id', 'deals_closed', 'revenue_realized']]
                recent.columns = ['Date', 'Experiment', 'Deals', 'Revenue ($)']
                outcome_html += f"<h3>Recent Activity (Last 5)</h3>{recent.to_html(index=False)}"
            else:
                outcome_html = "<p>Log file exists but contains no data yet.</p>"
        except Exception as e:
            outcome_html = f"<p class='error'>Error loading log data: {e}</p>"

    # Get P0/P1/P2 counts
    p0_count = len(plan_data.get('p0_experiments', []))
    p1_count = len(plan_data.get('p1_experiments', []))
    p2_count = len(plan_data.get('p2_experiments', []))
    
    # Get top EV
    top_ev = ranked_experiments[0].get('ev_per_hour', 0) if ranked_experiments else 0

    # Generate HTML
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MergeProof Monetization Dashboard</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #2E8B57;
            border-bottom: 3px solid #2E8B57;
            padding-bottom: 10px;
        }}
        h2 {{
            color: #333;
            border-bottom: 2px solid #EEE;
            padding-bottom: 5px;
            margin-top: 30px;
        }}
        .status {{
            background-color: #E8F5E9;
            padding: 15px;
            margin: 20px 0;
            border-radius: 5px;
            border-left: 4px solid #2E8B57;
        }}
        .status strong {{
            color: #1B5E20;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 15px 0;
        }}
        th, td {{
            border: 1px solid #DDD;
            padding: 10px;
            text-align: left;
        }}
        th {{
            background-color: #2E8B57;
            color: white;
            font-weight: 600;
        }}
        tr:nth-child(even) {{
            background-color: #f9f9f9;
        }}
        .error {{
            color: #d32f2f;
            background-color: #ffebee;
            padding: 10px;
            border-radius: 4px;
        }}
        .p0-badge {{
            background-color: #ff5722;
            color: white;
            padding: 2px 8px;
            border-radius: 3px;
            font-size: 0.85em;
        }}
        .p1-badge {{
            background-color: #ff9800;
            color: white;
            padding: 2px 8px;
            border-radius: 3px;
            font-size: 0.85em;
        }}
        .p2-badge {{
            background-color: #9e9e9e;
            color: white;
            padding: 2px 8px;
            border-radius: 3px;
            font-size: 0.85em;
        }}
        .footer {{
            margin-top: 30px;
            padding-top: 20px;
            border-top: 1px solid #EEE;
            color: #666;
            font-size: 0.9em;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📈 MergeProof Scientific Sprint Status</h1>
        
        <div class="status">
            <strong>P0 Focus:</strong> Execute top 3 tasks immediately.<br>
            <strong>Last Updated:</strong> {plan_data.get('ts', 'N/A')}<br>
            <strong>Plan ID:</strong> {plan_data.get('plan_id', 'N/A')}<br>
            <strong>Priority Breakdown:</strong> P0: {p0_count} | P1: {p1_count} | P2: {p2_count}<br>
            <strong>Top EV/Hour:</strong> ${top_ev:,.2f}
        </div>

        <h2>💰 Highest Expected Value (EV) Experiments (Top 10)</h2>
        {ranked_html}

        <h2>✅ Experiment Outcomes Summary</h2>
        {outcome_html}
        <p><small>Source: {log_source}</small></p>
        
        <div class="footer">
            <hr>
            <p><strong>Directive:</strong> Execute tasks based on the highest EV/Hour rank. Log all outcomes using <code>scripts/log_outcome.py</code>!</p>
            <p><em>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</em></p>
        </div>
    </div>
</body>
</html>
"""

    dashboard_path = GENERATED_DIR / "dashboard.html"
    try:
        with dashboard_path.open("w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"✅ [DASHBOARD] Generated dashboard at {dashboard_path.resolve()}")
        return True
    except Exception as e:
        print(f"[ERROR] Failed to write dashboard: {e}", file=sys.stderr)
        return False


if __name__ == "__main__":
    success = generate_dashboard()
    sys.exit(0 if success else 1)

