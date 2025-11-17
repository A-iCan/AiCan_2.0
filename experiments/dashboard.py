#!/usr/bin/env python3
"""
Experiment Monitoring Dashboard

Industry Pattern: Azure AI Foundry Observability + AWS SageMaker Studio
Provides real-time visibility into experiment status, metrics, and decisions

Run: streamlit run experiments/dashboard.py
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import streamlit as st
    import pandas as pd
    import plotly.express as px
    import plotly.graph_objects as go
except ImportError:
    print("❌ Missing dependencies. Run:")
    print("pip install streamlit pandas plotly")
    sys.exit(1)

try:
    import mlflow
    MLFLOW_AVAILABLE = True
except ImportError:
    MLFLOW_AVAILABLE = False

from datetime import datetime, timedelta


# Page config
st.set_page_config(
    page_title="AiCan Experiment Dashboard",
    page_icon="🔬",
    layout="wide"
)

# Title
st.title("🔬 AiCan Experiment Dashboard")
st.markdown("**Industry-Standard Experiment Monitoring** (Azure AI Foundry + AWS SageMaker pattern)")

# Sidebar
st.sidebar.header("Filters")
time_range = st.sidebar.selectbox(
    "Time Range",
    ["Last 24 hours", "Last 7 days", "Last 30 days", "All time"]
)

verdict_filter = st.sidebar.multiselect(
    "Verdict",
    ["KEEP", "INTEGRATE", "OMIT"],
    default=["KEEP", "INTEGRATE", "OMIT"]
)

# Main content
if MLFLOW_AVAILABLE:
    # Try to load MLflow data
    try:
        mlflow.set_tracking_uri(f"file://{Path.cwd()}/mlruns")

        # Search all runs
        all_runs = mlflow.search_runs(order_by=["start_time DESC"])

        if not all_runs.empty:
            # Filter by verdict
            if verdict_filter:
                all_runs = all_runs[all_runs['tags.verdict'].isin(verdict_filter)]

            # Metrics Overview
            st.header("📊 Metrics Overview")

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                total_experiments = len(all_runs)
                st.metric("Total Experiments", total_experiments)

            with col2:
                keep_count = len(all_runs[all_runs['tags.verdict'] == 'KEEP'])
                st.metric("KEEP Decisions", keep_count)

            with col3:
                avg_nnp = all_runs['metrics.nnp_score'].mean()
                st.metric("Average NNP Score", f"{avg_nnp:.3f}")

            with col4:
                active_experiments = len(all_runs[all_runs['tags.completed_at'].isna()])
                st.metric("Active Experiments", active_experiments)

            # Experiment Table
            st.header("📋 Experiment List")

            # Prepare data for display
            display_data = all_runs[[
                'tags.experiment_id',
                'tags.description',
                'tags.verdict',
                'metrics.nnp_score',
                'metrics.n_samples',
                'metrics.p_value',
                'tags.started_at',
                'tags.completed_at',
            ]].copy()

            display_data.columns = [
                'Experiment ID',
                'Description',
                'Verdict',
                'NNP Score',
                'Samples',
                'P-Value',
                'Started',
                'Completed',
            ]

            # Color code by verdict
            def highlight_verdict(row):
                if row['Verdict'] == 'KEEP':
                    return ['background-color: #d4edda'] * len(row)
                elif row['Verdict'] == 'INTEGRATE':
                    return ['background-color: #fff3cd'] * len(row)
                elif row['Verdict'] == 'OMIT':
                    return ['background-color: #f8d7da'] * len(row)
                return [''] * len(row)

            st.dataframe(display_data.style.apply(highlight_verdict, axis=1))

            # NNP Score Distribution
            st.header("📈 NNP Score Distribution")

            fig_nnp = px.histogram(
                all_runs,
                x='metrics.nnp_score',
                nbins=20,
                title="Distribution of NNP Scores",
                labels={'metrics.nnp_score': 'NNP Score'},
                color='tags.verdict',
                color_discrete_map={
                    'KEEP': '#28a745',
                    'INTEGRATE': '#ffc107',
                    'OMIT': '#dc3545'
                }
            )

            # Add threshold lines
            fig_nnp.add_vline(x=0.70, line_dash="dash", line_color="green",
                             annotation_text="KEEP (≥0.70)")
            fig_nnp.add_vline(x=0.40, line_dash="dash", line_color="orange",
                             annotation_text="INTEGRATE (≥0.40)")

            st.plotly_chart(fig_nnp, use_container_width=True)

            # Verdict Distribution
            st.header("🎯 Verdict Distribution")

            verdict_counts = all_runs['tags.verdict'].value_counts()

            fig_verdict = px.pie(
                values=verdict_counts.values,
                names=verdict_counts.index,
                title="Experiment Verdicts",
                color=verdict_counts.index,
                color_discrete_map={
                    'KEEP': '#28a745',
                    'INTEGRATE': '#ffc107',
                    'OMIT': '#dc3545'
                }
            )

            st.plotly_chart(fig_verdict, use_container_width=True)

            # Timeline
            st.header("📅 Experiment Timeline")

            if 'tags.completed_at' in all_runs.columns:
                timeline_data = all_runs[all_runs['tags.completed_at'].notna()].copy()

                if not timeline_data.empty:
                    timeline_data['started'] = pd.to_datetime(timeline_data['tags.started_at'])
                    timeline_data['completed'] = pd.to_datetime(timeline_data['tags.completed_at'])

                    fig_timeline = px.timeline(
                        timeline_data,
                        x_start='started',
                        x_end='completed',
                        y='tags.experiment_id',
                        color='tags.verdict',
                        title="Experiment Duration Timeline",
                        color_discrete_map={
                            'KEEP': '#28a745',
                            'INTEGRATE': '#ffc107',
                            'OMIT': '#dc3545'
                        }
                    )

                    st.plotly_chart(fig_timeline, use_container_width=True)

            # Metric Trends
            st.header("📉 Metric Trends Over Time")

            # Get metrics over time (if available)
            if 'metrics.final_bug_rate' in all_runs.columns:
                fig_trends = go.Figure()

                # Bug rate trend
                fig_trends.add_trace(go.Scatter(
                    x=all_runs['tags.started_at'],
                    y=all_runs['metrics.final_bug_rate'],
                    mode='lines+markers',
                    name='Bug Rate'
                ))

                # Coverage trend (if available)
                if 'metrics.final_coverage' in all_runs.columns:
                    fig_trends.add_trace(go.Scatter(
                        x=all_runs['tags.started_at'],
                        y=all_runs['metrics.final_coverage'],
                        mode='lines+markers',
                        name='Coverage',
                        yaxis='y2'
                    ))

                fig_trends.update_layout(
                    title="Metrics Improvement Over Time",
                    xaxis_title="Date",
                    yaxis_title="Bug Rate (%)",
                    yaxis2=dict(
                        title="Coverage (%)",
                        overlaying='y',
                        side='right'
                    )
                )

                st.plotly_chart(fig_trends, use_container_width=True)

        else:
            st.info("No experiments found. Run an experiment to see data here.")

    except Exception as e:
        st.error(f"Error loading MLflow data: {e}")
        st.info("Make sure MLflow tracking is set up. Run: python -m aican.science.mlflow_integration")

else:
    st.warning("MLflow not installed. Install with: pip install mlflow")
    st.info("Showing demo data...")

    # Demo data
    demo_data = pd.DataFrame({
        'Experiment ID': ['H6-E1', 'H3-E1', 'H2-E1'],
        'Description': [
            'Coverage requirements in CI',
            'Pre-commit security checks',
            'Framework validation'
        ],
        'Verdict': ['KEEP', 'KEEP', 'INTEGRATE'],
        'NNP Score': [0.78, 0.75, 0.55],
        'Status': ['Completed', 'Running', 'Proposed']
    })

    st.dataframe(demo_data)

# Capacity Monitoring
st.header("⚡ Capacity Monitoring")

col1, col2, col3 = st.columns(3)

with col1:
    jules_used = 12  # In practice, load from tracking
    jules_limit = 300
    jules_pct = (jules_used / jules_limit) * 100

    st.metric("Jules Capacity", f"{jules_used}/{jules_limit}")
    st.progress(jules_pct / 100)

with col2:
    review_used = 8  # In practice, load from tracking
    review_limit = 17
    review_pct = (review_used / review_limit) * 100

    st.metric("Review Capacity", f"{review_used}/{review_limit}")
    st.progress(review_pct / 100)
    st.caption("⚠️ PRIMARY BOTTLENECK")

with col3:
    decisions_used = 15  # In practice, load from tracking
    decisions_limit = 30
    decisions_pct = (decisions_used / decisions_limit) * 100

    st.metric("Decision Capacity", f"{decisions_used}/{decisions_limit}")
    st.progress(decisions_pct / 100)

# Industry Comparison
st.header("🏆 Industry Comparison")

industry_data = pd.DataFrame({
    'Company': ['Meta AI Lab', 'AWS SageMaker', 'Azure AI Foundry', 'Our Framework'],
    'Experiment Tracking': [10, 10, 10, 8],
    'Automation': [10, 9, 9, 6],
    'Monitoring': [9, 10, 10, 7],
    'Safe Deployment': [10, 10, 9, 5],
})

fig_industry = go.Figure()

for company in industry_data['Company']:
    company_data = industry_data[industry_data['Company'] == company].iloc[0]

    fig_industry.add_trace(go.Scatterpolar(
        r=[company_data['Experiment Tracking'], company_data['Automation'],
           company_data['Monitoring'], company_data['Safe Deployment']],
        theta=['Experiment Tracking', 'Automation', 'Monitoring', 'Safe Deployment'],
        fill='toself',
        name=company
    ))

fig_industry.update_layout(
    polar=dict(radialaxis=dict(visible=True, range=[0, 10])),
    showlegend=True,
    title="Feature Parity with Industry Leaders"
)

st.plotly_chart(fig_industry, use_container_width=True)

# Footer
st.markdown("---")
st.caption("AiCan Experiment Dashboard | Industry-Standard Monitoring (2024)")
st.caption("Patterns: Azure AI Foundry Observability + AWS SageMaker Studio + Meta AI Lab")
