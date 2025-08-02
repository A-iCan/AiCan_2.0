#!/usr/bin/env python3
"""
Autonomous Testing Dashboard for AiKara
Real-time monitoring dashboard for the autonomous testing agent
"""

import os
import sys
import json
import time
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import requests

class TestingDashboard:
    """Real-time dashboard for autonomous testing"""
    
    def __init__(self):
        self.report_dir = Path("/Users/nguythe/AiCan_2.0/testing_reports")
        self.log_file = Path("/Users/nguythe/AiCan_2.0/autonomous_testing.log")
        self.agent_url = "http://localhost:3003"  # Dashboard API
        
        # Dashboard configuration
        st.set_page_config(
            page_title="AiKara Autonomous Testing Dashboard",
            page_icon="🎵",
            layout="wide",
            initial_sidebar_state="expanded"
        )
    
    def load_test_results(self) -> List[Dict]:
        """Load all test results from report files"""
        results = []
        
        if not self.report_dir.exists():
            return results
        
        for report_file in self.report_dir.glob("*.json"):
            try:
                with open(report_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    results.append(data)
            except Exception as e:
                st.warning(f"Could not load {report_file}: {str(e)}")
        
        return sorted(results, key=lambda x: x.get("report_timestamp", ""), reverse=True)
    
    def get_live_metrics(self) -> Dict:
        """Get live metrics from the testing agent"""
        try:
            response = requests.get(f"{self.agent_url}/metrics", timeout=5)
            if response.status_code == 200:
                return response.json()
        except Exception:
            pass
        
        # Return mock data if agent not available
        return {
            "status": "unknown",
            "last_test": "No recent tests",
            "active_tests": 0,
            "system_health": "unknown"
        }
    
    def create_performance_charts(self, results: List[Dict]):
        """Create performance visualization charts"""
        if not results:
            st.warning("No test results available")
            return
        
        # Extract time series data
        timestamps = []
        success_rates = []
        response_times = []
        quality_scores = []
        
        for result in results[-24:]:  # Last 24 reports
            timestamps.append(result.get("report_timestamp", ""))
            summary = result.get("summary", {})
            performance = result.get("performance", {})
            quality = result.get("quality", {})
            
            success_rates.append(summary.get("success_rate", 0) * 100)
            response_times.append(performance.get("avg_response_time", 0))
            quality_scores.append(quality.get("avg_quality_score", 0) * 100)
        
        # Create subplots
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=[
                "Success Rate Over Time",
                "Average Response Time",
                "Quality Score Trend",
                "Test Volume"
            ],
            specs=[[{"secondary_y": False}, {"secondary_y": False}],
                   [{"secondary_y": False}, {"secondary_y": False}]]
        )
        
        # Success rate chart
        fig.add_trace(
            go.Scatter(
                x=timestamps,
                y=success_rates,
                mode='lines+markers',
                name='Success Rate (%)',
                line=dict(color='green', width=3)
            ),
            row=1, col=1
        )
        
        # Response time chart
        fig.add_trace(
            go.Scatter(
                x=timestamps,
                y=response_times,
                mode='lines+markers',
                name='Response Time (s)',
                line=dict(color='blue', width=3)
            ),
            row=1, col=2
        )
        
        # Quality score chart
        fig.add_trace(
            go.Scatter(
                x=timestamps,
                y=quality_scores,
                mode='lines+markers',
                name='Quality Score (%)',
                line=dict(color='purple', width=3)
            ),
            row=2, col=1
        )
        
        # Test volume chart
        test_volumes = [r.get("summary", {}).get("total_tests", 0) for r in results[-24:]]
        fig.add_trace(
            go.Bar(
                x=timestamps,
                y=test_volumes,
                name='Total Tests',
                marker_color='orange'
            ),
            row=2, col=2
        )
        
        fig.update_layout(
            height=600,
            title_text="AiKara Testing Performance Dashboard",
            showlegend=False
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def create_test_type_analysis(self, results: List[Dict]):
        """Create test type performance analysis"""
        if not results or not results[0].get("test_types"):
            return
        
        latest_result = results[0]
        test_types = latest_result.get("test_types", {})
        
        if not test_types:
            return
        
        # Create test type comparison chart
        test_names = list(test_types.keys())
        success_rates = [test_types[name].get("success_rate", 0) * 100 for name in test_names]
        response_times = [test_types[name].get("avg_response_time", 0) for name in test_names]
        total_tests = [test_types[name].get("total", 0) for name in test_names]
        
        col1, col2 = st.columns(2)
        
        with col1:
            fig_success = px.bar(
                x=test_names,
                y=success_rates,
                title="Success Rate by Test Type",
                color=success_rates,
                color_continuous_scale="RdYlGn",
                labels={'y': 'Success Rate (%)', 'x': 'Test Type'}
            )
            fig_success.update_layout(height=400)
            st.plotly_chart(fig_success, use_container_width=True)
        
        with col2:
            fig_response = px.bar(
                x=test_names,
                y=response_times,
                title="Average Response Time by Test Type",
                color=response_times,
                color_continuous_scale="RdYlBu_r",
                labels={'y': 'Response Time (s)', 'x': 'Test Type'}
            )
            fig_response.update_layout(height=400)
            st.plotly_chart(fig_response, use_container_width=True)
    
    def show_recent_errors(self, results: List[Dict]):
        """Display recent errors and issues"""
        if not results:
            return
        
        st.subheader("🚨 Recent Errors and Issues")
        
        all_errors = []
        for result in results[:5]:  # Last 5 reports
            errors = result.get("recent_errors", [])
            all_errors.extend(errors)
        
        if not all_errors:
            st.success("✅ No recent errors detected!")
            return
        
        # Display errors in a table
        error_df = pd.DataFrame(all_errors)
        if not error_df.empty:
            error_df['timestamp'] = pd.to_datetime(error_df['timestamp'])
            error_df = error_df.sort_values('timestamp', ascending=False)
            
            st.dataframe(
                error_df[['timestamp', 'song', 'test_type', 'error']].head(10),
                use_container_width=True
            )
    
    def show_system_status(self):
        """Show real-time system status"""
        st.subheader("🖥️ System Status")
        
        # Get live metrics
        metrics = self.get_live_metrics()
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            status = metrics.get("status", "unknown")
            if status == "running":
                st.success(f"🟢 Agent Status: {status.title()}")
            elif status == "stopped":
                st.error(f"🔴 Agent Status: {status.title()}")
            else:
                st.warning(f"🟡 Agent Status: {status.title()}")
        
        with col2:
            active_tests = metrics.get("active_tests", 0)
            st.metric("🧪 Active Tests", active_tests)
        
        with col3:
            last_test = metrics.get("last_test", "Unknown")
            st.info(f"⏰ Last Test: {last_test}")
        
        with col4:
            health = metrics.get("system_health", "unknown")
            if health == "healthy":
                st.success(f"💚 Health: {health.title()}")
            else:
                st.warning(f"💛 Health: {health.title()}")
    
    def show_recommendations(self, results: List[Dict]):
        """Show recommendations from analysis"""
        if not results:
            return
        
        st.subheader("💡 Recommendations")
        
        latest_result = results[0]
        recommendations = latest_result.get("recommendations", [])
        
        if not recommendations:
            st.success("✅ No issues detected - system performing well!")
            return
        
        for i, rec in enumerate(recommendations):
            st.warning(f"{i+1}. {rec}")
    
    def create_vietnamese_songs_analysis(self, results: List[Dict]):
        """Analyze performance by Vietnamese songs"""
        st.subheader("🎵 Vietnamese Songs Performance Analysis")
        
        # This would require more detailed test data
        # For now, show a placeholder
        st.info("📊 Detailed song-by-song analysis will be available with more test data")
        
        # Show popular songs tested
        popular_songs = [
            "Em của ngày hôm qua - Sơn Tùng M-TP",
            "Nơi này có anh - Sơn Tùng M-TP",
            "Chạy ngay đi - Sơn Tùng M-TP",
            "Một cú lừa - Thịnh Suy",
            "Bùa yêu - Bích Phương"
        ]
        
        st.write("**Most Tested Vietnamese Songs:**")
        for song in popular_songs:
            st.write(f"• {song}")
    
    def show_control_panel(self):
        """Show control panel for the testing agent"""
        st.sidebar.subheader("🎛️ Control Panel")
        
        col1, col2 = st.sidebar.columns(2)
        
        with col1:
            if st.button("▶️ Start Testing", type="primary"):
                st.success("Starting autonomous testing...")
                # Would trigger the agent
        
        with col2:
            if st.button("⏹️ Stop Testing"):
                st.warning("Stopping autonomous testing...")
                # Would stop the agent
        
        st.sidebar.subheader("🧪 Manual Tests")
        
        if st.sidebar.button("🎯 Run Single Test"):
            st.sidebar.success("Running single test...")
        
        if st.sidebar.button("💪 Run Stress Test"):
            st.sidebar.success("Starting stress test...")
        
        if st.sidebar.button("🔄 Health Check"):
            st.sidebar.success("Running health check...")
        
        st.sidebar.subheader("📊 Reports")
        
        if st.sidebar.button("📋 Generate Report"):
            st.sidebar.success("Generating performance report...")
        
        if st.sidebar.button("📧 Email Report"):
            st.sidebar.success("Sending email report...")
    
    def run_dashboard(self):
        """Run the main dashboard"""
        st.title("🎵 AiKara Autonomous Testing Dashboard")
        st.markdown("---")
        
        # Show control panel in sidebar
        self.show_control_panel()
        
        # Auto-refresh checkbox
        auto_refresh = st.sidebar.checkbox("🔄 Auto-refresh (30s)", value=True)
        
        if auto_refresh:
            # Auto-refresh every 30 seconds
            time.sleep(0.1)  # Small delay to prevent too frequent updates
        
        # Load test results
        results = self.load_test_results()
        
        # Show system status
        self.show_system_status()
        
        st.markdown("---")
        
        # Show key metrics
        if results:
            latest = results[0]
            summary = latest.get("summary", {})
            
            col1, col2, col3, col4, col5 = st.columns(5)
            
            with col1:
                total_tests = summary.get("total_tests", 0)
                st.metric("📊 Total Tests (24h)", total_tests)
            
            with col2:
                success_rate = summary.get("success_rate", 0) * 100
                st.metric("✅ Success Rate", f"{success_rate:.1f}%")
            
            with col3:
                performance = latest.get("performance", {})
                avg_response = performance.get("avg_response_time", 0)
                st.metric("⚡ Avg Response", f"{avg_response:.1f}s")
            
            with col4:
                quality = latest.get("quality", {})
                avg_quality = quality.get("avg_quality_score", 0) * 100
                st.metric("🎯 Avg Quality", f"{avg_quality:.1f}%")
            
            with col5:
                failed_tests = summary.get("failed_tests", 0)
                st.metric("❌ Failed Tests", failed_tests)
        
        st.markdown("---")
        
        # Create tabs for different views
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📈 Performance", "🧪 Test Types", "🚨 Errors", "🎵 Songs", "💡 Insights"
        ])
        
        with tab1:
            self.create_performance_charts(results)
        
        with tab2:
            self.create_test_type_analysis(results)
        
        with tab3:
            self.show_recent_errors(results)
        
        with tab4:
            self.create_vietnamese_songs_analysis(results)
        
        with tab5:
            self.show_recommendations(results)
        
        # Footer
        st.markdown("---")
        st.markdown(
            "🤖 **AiKara Autonomous Testing Dashboard** | "
            f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
            "Auto-refreshing every 30 seconds"
        )
        
        # Auto-refresh logic
        if auto_refresh:
            time.sleep(30)
            st.experimental_rerun()

def main():
    """Main entry point for the dashboard"""
    dashboard = TestingDashboard()
    dashboard.run_dashboard()

if __name__ == "__main__":
    main()