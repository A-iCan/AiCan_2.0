
# Enterprise Security Headers
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "1; mode=block",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Content-Security-Policy": "default-src 'self'",
    "Referrer-Policy": "strict-origin-when-cross-origin"
}

def add_security_headers(response):
    """Add enterprise security headers to response"""
    for header, value in SECURITY_HEADERS.items():
        response.headers[header] = value
    return response

import json
import os
import random
from datetime import datetime, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Page config
st.set_page_config(
    page_title="AiCan 2.0 - AI Video Content Platform",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for professional styling
st.markdown(
    """
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        background: linear-gradient(120deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        padding: 1rem 0;
    }
    .metric-card {
        background: white;
        border-radius: 10px;
        padding: 1.5rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin: 0.5rem 0;
    }
    .status-badge {
        padding: 0.25rem 0.75rem;
        border-radius: 20px;
        font-size: 0.875rem;
        font-weight: 500;
    }
    .status-script { background: #e3f2fd; color: #1976d2; }
    .status-vo { background: #f3e5f5; color: #7b1fa2; }
    .status-ae { background: #fff3e0; color: #f57c00; }
    .status-runway { background: #e8f5e9; color: #388e3c; }
    .status-edit { background: #fce4ec; color: #c2185b; }
    .status-published { background: #e0f2f1; color: #00796b; }
</style>
""",
    unsafe_allow_html=True,
)

# Initialize session state
if "videos" not in st.session_state:
    st.session_state.videos = []
if "total_videos" not in st.session_state:
    st.session_state.total_videos = 0
if "api_key" not in st.session_state:
    st.session_state.api_key = os.getenv("OPENAI_API_KEY", "")

# Header
st.markdown('<h1 class="main-header">🎬 AiCan 2.0</h1>', unsafe_allow_html=True)
st.markdown(
    '<p style="text-align: center; font-size: 1.2rem; color: #666;">AI-Powered Video Content Generation Platform</p>',
    unsafe_allow_html=True,
)

# Sidebar
with st.sidebar:
    st.markdown("### 🚀 Quick Actions")

    if st.button("📝 New Video Project", use_container_width=True):
        st.session_state.show_generator = True

    if st.button("🎯 Batch Generate", use_container_width=True):
        st.session_state.show_batch = True

    st.markdown("---")

    st.markdown("### ⚙️ Settings")
    api_key = st.text_input(
        "OpenAI API Key", value=st.session_state.api_key, type="password"
    )
    if api_key:
        st.session_state.api_key = api_key

    st.selectbox(
        "Default Style", ["Professional", "Casual", "Educational", "Entertainment"]
    )
    st.slider("Video Duration Target", 30, 300, 60, step=30, format="%d sec")

    st.markdown("---")
    st.markdown("### 📊 Platform Stats")
    st.metric("Total Videos", f"{st.session_state.total_videos:,}")
    st.metric("This Week", "+47")
    st.metric("Avg. Production Time", "3.2 hrs")

# Main content area with tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["📊 Dashboard", "🎬 Generator", "📈 Analytics", "🔄 Pipeline", "💡 AI Insights"]
)

with tab1:
    # Dashboard metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Videos Today", "12", "+3 from yesterday")
        st.markdown("</div>", unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("In Production", "28", "5 ready to publish")
        st.markdown("</div>", unsafe_allow_html=True)

    with col3:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Published", "156", "+22 this week")
        st.markdown("</div>", unsafe_allow_html=True)

    with col4:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Total Views", "1.2M", "+15% growth")
        st.markdown("</div>", unsafe_allow_html=True)

    # Production pipeline visualization
    st.markdown("### 🎯 Production Pipeline")

    # Sample data for pipeline
    pipeline_data = {
        "Stage": [
            "Script",
            "Voice Over",
            "After Effects",
            "Runway ML",
            "Final Edit",
            "Published",
        ],
        "Count": [15, 12, 8, 6, 4, 3],
        "Avg Time (hrs)": [0.5, 1.0, 2.0, 1.5, 1.0, 0.2],
    }

    col1, col2 = st.columns(2)

    with col1:
        fig = px.funnel(
            pipeline_data,
            y="Stage",
            x="Count",
            title="Current Pipeline Status",
            color_discrete_sequence=["#667eea"],
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.bar(
            pipeline_data,
            x="Stage",
            y="Avg Time (hrs)",
            title="Average Time per Stage",
            color_discrete_sequence=["#764ba2"],
        )
        st.plotly_chart(fig, use_container_width=True)

    # Recent videos table
    st.markdown("### 📺 Recent Productions")

    recent_videos = pd.DataFrame(
        {
            "Title": [
                "AI Trends 2025",
                "Machine Learning Basics",
                "Data Science Tutorial",
                "Python for Beginners",
                "Cloud Architecture",
            ],
            "Status": ["Published", "Final Edit", "Runway ML", "Voice Over", "Script"],
            "Duration": ["2:15", "3:45", "1:30", "4:20", "2:00"],
            "Created": [
                "2 hours ago",
                "5 hours ago",
                "1 day ago",
                "2 days ago",
                "3 days ago",
            ],
            "Performance": [
                "🔥 Trending",
                "📈 Growing",
                "✅ Steady",
                "🆕 New",
                "📝 Draft",
            ],
        }
    )

    st.dataframe(recent_videos, use_container_width=True, height=200)

with tab2:
    st.markdown("### 🎬 AI Video Generator")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.markdown("#### Video Configuration")

        video_title = st.text_input(
            "Video Title", placeholder="Enter your video title..."
        )
        video_topic = st.text_area(
            "Topic/Description", placeholder="Describe what the video should cover..."
        )

        col_a, col_b = st.columns(2)
        with col_a:
            video_style = st.selectbox(
                "Style",
                [
                    "Professional",
                    "Casual",
                    "Educational",
                    "Entertainment",
                    "Documentary",
                ],
            )
            target_audience = st.selectbox(
                "Target Audience",
                ["General", "Technical", "Business", "Students", "Kids"],
            )

        with col_b:
            duration = st.select_slider(
                "Duration",
                options=["30s", "60s", "90s", "2min", "3min", "5min"],
                value="60s",
            )
            voice_type = st.selectbox(
                "Voice Type",
                ["Natural Male", "Natural Female", "Energetic", "Calm", "Professional"],
            )

        st.markdown("#### Advanced Options")
        with st.expander("🎨 Visual Settings"):
            col_c, col_d = st.columns(2)
            with col_c:
                st.selectbox(
                    "Animation Style", ["Modern", "Minimalist", "Colorful", "Corporate"]
                )
                st.selectbox(
                    "Color Scheme", ["Auto", "Blue", "Green", "Purple", "Custom"]
                )
            with col_d:
                st.selectbox(
                    "Transitions", ["Smooth", "Dynamic", "Minimal", "Creative"]
                )
                st.slider("Animation Speed", 0.5, 2.0, 1.0, step=0.1)

    with col2:
        st.markdown("#### AI Assistant")

        if st.session_state.api_key:
            st.success("✅ AI Connected")
        else:
            st.warning("⚠️ Add API key for AI features")

        st.markdown("**Suggested Topics:**")
        suggestions = [
            "🔥 Trending: AI in 2025",
            "📚 Tutorial: Python Basics",
            "💡 Explainer: Blockchain",
            "🎯 How-to: Data Analysis",
        ]
        for suggestion in suggestions:
            if st.button(suggestion, key=f"sug_{suggestion}"):
                st.info(f"Selected: {suggestion}")

        st.markdown("---")

        if st.button("🚀 Generate Video", use_container_width=True, type="primary"):
            with st.spinner("Generating your video..."):
                progress = st.progress(0)
                for i in range(100):
                    progress.progress(i + 1)
                st.success("✅ Video generated successfully!")
                st.balloons()

with tab3:
    st.markdown("### 📈 Analytics Dashboard")

    # Time series data
    dates = pd.date_range(end=datetime.now(), periods=30, freq="D")
    views_data = pd.DataFrame(
        {
            "Date": dates,
            "Views": [random.randint(1000, 5000) + i * 50 for i in range(30)],
            "Engagement": [random.randint(60, 90) + i * 0.5 for i in range(30)],
        }
    )

    col1, col2 = st.columns(2)

    with col1:
        fig = px.line(
            views_data,
            x="Date",
            y="Views",
            title="Video Views (30 days)",
            line_shape="spline",
        )
        fig.update_traces(line_color="#667eea")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = px.area(
            views_data,
            x="Date",
            y="Engagement",
            title="Engagement Rate %",
            line_shape="spline",
        )
        fig.update_traces(line_color="#764ba2", fillcolor="rgba(118, 75, 162, 0.2)")
        st.plotly_chart(fig, use_container_width=True)

    # Performance metrics
    st.markdown("#### 🎯 Top Performing Videos")

    top_videos = pd.DataFrame(
        {
            "Video": [
                "AI Trends",
                "ML Tutorial",
                "Data Science 101",
                "Python Guide",
                "Cloud Basics",
            ],
            "Views": [45000, 38000, 32000, 28000, 25000],
            "Likes": [2800, 2400, 2100, 1900, 1700],
            "Shares": [450, 380, 320, 280, 250],
            "CTR %": [8.2, 7.5, 6.9, 6.3, 5.8],
        }
    )

    fig = go.Figure(
        data=[
            go.Bar(
                name="Views/100", x=top_videos["Video"], y=top_videos["Views"] / 100
            ),
            go.Bar(name="Likes/10", x=top_videos["Video"], y=top_videos["Likes"] / 10),
            go.Bar(name="Shares", x=top_videos["Video"], y=top_videos["Shares"]),
        ]
    )
    fig.update_layout(title="Video Performance Comparison", barmode="group")
    st.plotly_chart(fig, use_container_width=True)

with tab4:
    st.markdown("### 🔄 Workflow Pipeline")

    # Pipeline status
    col1, col2 = st.columns([1, 2])

    with col1:
        st.markdown("#### Active Workflows")

        workflows = {
            "🟢 Running": 8,
            "🟡 Queued": 12,
            "🔵 Processing": 5,
            "✅ Completed": 34,
            "❌ Failed": 2,
        }

        for status, count in workflows.items():
            st.markdown(f"{status}: **{count}**")

        st.markdown("---")

        if st.button("⚡ Optimize Pipeline", use_container_width=True):
            st.info("Pipeline optimization initiated...")

    with col2:
        st.markdown("#### Workflow Visualization")

        # Sankey diagram for workflow
        fig = go.Figure(
            data=[
                go.Sankey(
                    node=dict(
                        pad=15,
                        thickness=20,
                        line=dict(color="black", width=0.5),
                        label=[
                            "Input",
                            "Script Gen",
                            "Voice Over",
                            "Video Gen",
                            "Editing",
                            "Output",
                        ],
                        color=[
                            "#667eea",
                            "#9c88ff",
                            "#8c7ae6",
                            "#5f27cd",
                            "#44bd32",
                            "#00d2d3",
                        ],
                    ),
                    link=dict(
                        source=[0, 1, 2, 3, 4],
                        target=[1, 2, 3, 4, 5],
                        value=[10, 8, 7, 6, 5],
                    ),
                )
            ]
        )

        fig.update_layout(title_text="Production Flow", font_size=10, height=400)
        st.plotly_chart(fig, use_container_width=True)

with tab5:
    st.markdown("### 💡 AI Insights & Recommendations")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 🎯 Content Recommendations")

        recommendations = [
            {
                "title": "AI Ethics Explained",
                "score": 92,
                "reason": "Trending topic + high engagement",
            },
            {
                "title": "Quantum Computing Basics",
                "score": 88,
                "reason": "Growing search volume",
            },
            {
                "title": "Sustainable Tech",
                "score": 85,
                "reason": "Audience interest match",
            },
            {
                "title": "Web3 Development",
                "score": 82,
                "reason": "Competitive advantage",
            },
        ]

        for rec in recommendations:
            with st.container():
                st.markdown(f"**{rec['title']}**")
                st.progress(rec["score"] / 100)
                st.caption(f"Score: {rec['score']}% - {rec['reason']}")

    with col2:
        st.markdown("#### 📊 Performance Predictions")

        # Prediction chart
        future_dates = pd.date_range(start=datetime.now(), periods=7, freq="D")
        predictions = pd.DataFrame(
            {
                "Date": future_dates,
                "Predicted Views": [5000, 5200, 5400, 5800, 6200, 6500, 7000],
                "Confidence": [0.95, 0.92, 0.88, 0.85, 0.82, 0.78, 0.75],
            }
        )

        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=predictions["Date"],
                y=predictions["Predicted Views"],
                mode="lines+markers",
                name="Predicted Views",
                line=dict(color="#667eea", width=3),
            )
        )

        fig.update_layout(title="7-Day View Forecast", height=300)
        st.plotly_chart(fig, use_container_width=True)

        st.info(
            "💡 **Insight**: Upload schedule optimized for Tuesday & Thursday will increase views by 23%"
        )

# Footer
st.markdown("---")
col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("**AiCan 2.0** © 2025")
with col2:
    st.markdown(
        "🚀 [API Docs](https://docs.aican.io) | 📧 [Support](mailto:support@aican.io)"
    )
with col3:
    st.markdown("Made with ❤️ by Tu Nguyen")
