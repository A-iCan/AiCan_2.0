#!/usr/bin/env python3
"""
AiCan 2.0 - 80% AI Grind Workflow Dashboard
==========================================

Real-time Streamlit dashboard for monitoring and controlling the AI Grind workflow system.
Provides live status updates, performance metrics, and interactive controls.
"""

import streamlit as st
import asyncio
import json
import time
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys
import os

# Add the current directory to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from aican_80_percent_ai_grind_orchestrator import AiGrindOrchestrator, TaskDefinition
    from aican_ai_tools_integration import AIToolsIntegrationHub
except ImportError:
    st.error("Could not import orchestrator modules. Please ensure they are in the same directory.")
    st.stop()

# Page configuration
st.set_page_config(
    page_title="AiCan 2.0 - AI Grind Dashboard",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
.main-header {
    font-size: 2.5rem;
    color: #1f77b4;
    text-align: center;
    margin-bottom: 2rem;
}
.metric-container {
    background-color: #f0f2f6;
    padding: 1rem;
    border-radius: 0.5rem;
    margin: 0.5rem;
}
.status-healthy { color: #28a745; }
.status-warning { color: #ffc107; }
.status-error { color: #dc3545; }
.tool-card {
    border: 1px solid #ddd;
    border-radius: 8px;
    padding: 1rem;
    margin: 0.5rem;
    background-color: white;
}
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'orchestrator' not in st.session_state:
    st.session_state.orchestrator = None
if 'tools_hub' not in st.session_state:
    st.session_state.tools_hub = AIToolsIntegrationHub()
if 'auto_refresh' not in st.session_state:
    st.session_state.auto_refresh = True
if 'last_update' not in st.session_state:
    st.session_state.last_update = datetime.now()

# Header
st.markdown('<h1 class="main-header">🤖 AiCan 2.0 - AI Grind Workflow Dashboard</h1>', unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.header("⚙️ Control Panel")
    
    # Auto-refresh toggle
    auto_refresh = st.toggle("Auto Refresh", value=st.session_state.auto_refresh)
    st.session_state.auto_refresh = auto_refresh
    
    if auto_refresh:
        refresh_interval = st.selectbox("Refresh Interval", [5, 10, 30, 60], index=1)
        st.write(f"Refreshing every {refresh_interval} seconds")
    
    # Manual refresh button
    if st.button("🔄 Refresh Now"):
        st.rerun()
    
    # System controls
    st.subheader("🎛️ System Controls")
    
    if st.button("🚀 Initialize Orchestrator"):
        try:
            st.session_state.orchestrator = AiGrindOrchestrator()
            st.success("Orchestrator initialized successfully!")
        except Exception as e:
            st.error(f"Error initializing orchestrator: {e}")
    
    if st.button("🏥 Health Check All Tools"):
        with st.spinner("Performing health check..."):
            try:
                health_status = asyncio.run(st.session_state.tools_hub.health_check())
                st.session_state.health_status = health_status
                st.success("Health check completed!")
            except Exception as e:
                st.error(f"Health check failed: {e}")

# Main content tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 Overview", "🔧 Tools Status", "📋 Tasks", "⚡ Quick Actions", "📈 Analytics"])

with tab1:
    st.header("📊 System Overview")
    
    # Status metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.session_state.orchestrator:
            status = asyncio.run(st.session_state.orchestrator.get_status())
            total_tasks = status['tasks']['total']
            completed_tasks = status['tasks']['completed']
        else:
            total_tasks = 0
            completed_tasks = 0
        
        st.metric(
            label="Total Tasks",
            value=total_tasks,
            delta=f"✅ {completed_tasks} completed"
        )
    
    with col2:
        available_tools = len(st.session_state.tools_hub.get_available_tools())
        st.metric(
            label="Available Tools", 
            value=available_tools,
            delta="🔧 All integrated"
        )
    
    with col3:
        if st.session_state.orchestrator:
            uptime = status.get('uptime', '0:00:00')
        else:
            uptime = "Not running"
        
        st.metric(
            label="System Uptime",
            value=uptime,
            delta="🕐 Active"
        )
    
    with col4:
        if hasattr(st.session_state, 'health_status'):
            healthy_tools = sum(1 for tool in st.session_state.health_status.values() 
                              if tool.get('status') == 'healthy')
            total_tools = len(st.session_state.health_status)
            health_percentage = (healthy_tools / total_tools * 100) if total_tools > 0 else 0
        else:
            health_percentage = 0
        
        st.metric(
            label="System Health",
            value=f"{health_percentage:.1f}%",
            delta="🟢 Operational" if health_percentage > 80 else "🟡 Check needed"
        )
    
    # Current workflow status
    st.subheader("🔄 Current Workflow Status")
    
    if st.session_state.orchestrator:
        status_data = asyncio.run(st.session_state.orchestrator.get_status())
        
        # Create a simple workflow visualization
        workflow_steps = ["Planning", "Research", "Development", "Testing", "Deployment"]
        current_step = 2  # Example current step
        
        progress_cols = st.columns(len(workflow_steps))
        for i, (col, step) in enumerate(zip(progress_cols, workflow_steps)):
            with col:
                if i < current_step:
                    st.success(f"✅ {step}")
                elif i == current_step:
                    st.info(f"🔄 {step}")
                else:
                    st.write(f"⏳ {step}")
    else:
        st.info("Initialize the orchestrator to see workflow status")

with tab2:
    st.header("🔧 AI Tools Status")
    
    # Tools grid
    tools = st.session_state.tools_hub.get_available_tools()
    
    # Create a grid of tool cards
    cols = st.columns(4)
    for i, tool in enumerate(tools):
        with cols[i % 4]:
            with st.container():
                st.markdown(f"### {tool.upper()}")
                
                # Get tool status
                if hasattr(st.session_state, 'health_status') and tool in st.session_state.health_status:
                    tool_status = st.session_state.health_status[tool]
                    status = tool_status.get('status', 'unknown')
                    
                    if status == 'healthy':
                        st.success("🟢 Healthy")
                    elif status == 'error':
                        st.error(f"🔴 Error: {tool_status.get('error', 'Unknown error')}")
                    else:
                        st.warning("🟡 Unknown")
                else:
                    st.info("🔵 Not checked")
                
                # Quick test button
                if st.button(f"Test {tool}", key=f"test_{tool}"):
                    with st.spinner(f"Testing {tool}..."):
                        try:
                            result = asyncio.run(st.session_state.tools_hub.execute_tool(tool, {"test": True}))
                            if result.get("status") == "error":
                                st.error(f"Test failed: {result.get('error')}")
                            else:
                                st.success("Test passed!")
                        except Exception as e:
                            st.error(f"Test error: {e}")

with tab3:
    st.header("📋 Task Management")
    
    # Task creation form
    with st.expander("➕ Create New Task"):
        with st.form("new_task"):
            task_name = st.text_input("Task Name")
            task_description = st.text_area("Task Description")
            
            # Tool selection
            available_tools = st.session_state.tools_hub.get_available_tools()
            selected_tools = st.multiselect("Required Tools", available_tools, default=available_tools[:3])
            
            # Task input data
            st.subheader("Task Input Data")
            input_json = st.text_area("Input Data (JSON format)", value='{"example": "data"}')
            
            if st.form_submit_button("Create Task"):
                if task_name and task_description:
                    try:
                        input_data = json.loads(input_json) if input_json else {}
                        task = TaskDefinition(
                            id=f"task_{int(time.time())}",
                            name=task_name,
                            description=task_description,
                            required_tools=selected_tools,
                            input_data=input_data
                        )
                        
                        if st.session_state.orchestrator:
                            asyncio.run(st.session_state.orchestrator.add_task(task))
                            st.success(f"Task '{task_name}' created successfully!")
                        else:
                            st.error("Please initialize the orchestrator first")
                    except json.JSONDecodeError:
                        st.error("Invalid JSON format in input data")
                    except Exception as e:
                        st.error(f"Error creating task: {e}")
                else:
                    st.error("Please fill in task name and description")
    
    # Task list
    st.subheader("📝 Current Tasks")
    
    if st.session_state.orchestrator:
        status_data = asyncio.run(st.session_state.orchestrator.get_status())
        
        if status_data['tasks']['total'] > 0:
            # Create a tasks dataframe for display
            tasks_data = []
            for task_id, task in st.session_state.orchestrator.tasks.items():
                tasks_data.append({
                    "ID": task_id,
                    "Name": task.name,
                    "Status": task.status,
                    "Tools": ", ".join(task.required_tools),
                    "Created": task.created_at.strftime("%H:%M:%S")
                })
            
            df = pd.DataFrame(tasks_data)
            st.dataframe(df, use_container_width=True)
            
            # Task execution buttons
            st.subheader("🚀 Execute Tasks")
            task_ids = [task.id for task in st.session_state.orchestrator.tasks.values() 
                       if task.status == "pending"]
            
            if task_ids:
                selected_task = st.selectbox("Select Task to Execute", task_ids)
                
                if st.button("Execute Selected Task"):
                    with st.spinner("Executing task..."):
                        try:
                            result = asyncio.run(st.session_state.orchestrator.execute_task(selected_task))
                            st.success("Task executed successfully!")
                            st.json(result)
                        except Exception as e:
                            st.error(f"Task execution failed: {e}")
            else:
                st.info("No pending tasks available for execution")
        else:
            st.info("No tasks created yet. Use the form above to create a new task.")
    else:
        st.info("Initialize the orchestrator to see and manage tasks")

with tab4:
    st.header("⚡ Quick Actions")
    
    # Predefined workflow templates
    st.subheader("🎯 Workflow Templates")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🌐 Web Development Workflow"):
            if st.session_state.orchestrator:
                workflow_def = {
                    "name": "Web Development Project",
                    "tasks": [
                        {
                            "name": "project_planning",
                            "description": "Plan web development project",
                            "required_tools": ["chatgpt", "langgraph"],
                            "input_data": {"project_type": "web_app"}
                        },
                        {
                            "name": "development",
                            "description": "Develop the application",
                            "required_tools": ["vscode_copilot", "autogen"],
                            "input_data": {"tech_stack": "react_fastapi"}
                        },
                        {
                            "name": "deployment",
                            "description": "Deploy and monitor",
                            "required_tools": ["n8n", "streamlit"],
                            "input_data": {"environment": "production"}
                        }
                    ]
                }
                
                with st.spinner("Executing web development workflow..."):
                    try:
                        result = asyncio.run(st.session_state.orchestrator.execute_workflow(workflow_def))
                        st.success("Web development workflow completed!")
                        st.json(result)
                    except Exception as e:
                        st.error(f"Workflow execution failed: {e}")
            else:
                st.error("Please initialize the orchestrator first")
    
    with col2:
        if st.button("🔬 Research & Analysis Workflow"):
            if st.session_state.orchestrator:
                workflow_def = {
                    "name": "Research and Analysis Project",
                    "tasks": [
                        {
                            "name": "research",
                            "description": "Conduct comprehensive research",
                            "required_tools": ["gemini", "chatgpt"],
                            "input_data": {"topic": "AI trends"}
                        },
                        {
                            "name": "analysis",
                            "description": "Deep analysis of findings",
                            "required_tools": ["grok", "autogen"],
                            "input_data": {"analysis_type": "comprehensive"}
                        },
                        {
                            "name": "visualization",
                            "description": "Create visualizations",
                            "required_tools": ["streamlit"],
                            "input_data": {"chart_types": ["trends", "metrics"]}
                        }
                    ]
                }
                
                with st.spinner("Executing research workflow..."):
                    try:
                        result = asyncio.run(st.session_state.orchestrator.execute_workflow(workflow_def))
                        st.success("Research workflow completed!")
                        st.json(result)
                    except Exception as e:
                        st.error(f"Workflow execution failed: {e}")
            else:
                st.error("Please initialize the orchestrator first")
    
    # Individual tool testing
    st.subheader("🔧 Individual Tool Testing")
    
    selected_tool = st.selectbox("Select Tool to Test", st.session_state.tools_hub.get_available_tools())
    test_input = st.text_area("Test Input (JSON)", value='{"test": true, "prompt": "Hello AI!"}')
    
    if st.button("🧪 Test Tool"):
        try:
            test_data = json.loads(test_input)
            with st.spinner(f"Testing {selected_tool}..."):
                result = asyncio.run(st.session_state.tools_hub.execute_tool(selected_tool, test_data))
                st.success(f"{selected_tool} test completed!")
                st.json(result)
        except json.JSONDecodeError:
            st.error("Invalid JSON format in test input")
        except Exception as e:
            st.error(f"Tool test failed: {e}")

with tab5:
    st.header("📈 Analytics & Performance")
    
    # Performance metrics
    if st.session_state.orchestrator:
        status_data = asyncio.run(st.session_state.orchestrator.get_status())
        metrics = status_data.get('metrics', {})
        
        # Metrics overview
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Tasks Completed", metrics.get('tasks_completed', 0))
            st.metric("Tasks Failed", metrics.get('tasks_failed', 0))
        
        with col2:
            st.metric("Average Task Time", f"{metrics.get('average_task_time', 0):.2f}s")
            st.metric("Error Rate", f"{metrics.get('error_rate', 0) * 100:.1f}%")
        
        with col3:
            total_time = metrics.get('total_execution_time', 0)
            st.metric("Total Execution Time", f"{total_time:.1f}s")
        
        # Tool utilization chart
        st.subheader("🔧 Tool Utilization")
        
        tool_usage = metrics.get('tool_utilization', {})
        if tool_usage:
            df_tools = pd.DataFrame(list(tool_usage.items()), columns=['Tool', 'Usage Count'])
            
            fig = px.bar(df_tools, x='Tool', y='Usage Count', 
                        title="Tool Usage Statistics",
                        color='Usage Count',
                        color_continuous_scale='viridis')
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No tool usage data available yet")
        
        # Task status distribution
        st.subheader("📊 Task Status Distribution")
        
        task_status = status_data.get('tasks', {})
        status_data_chart = {
            'Status': ['Pending', 'Running', 'Completed', 'Failed'],
            'Count': [
                task_status.get('pending', 0),
                task_status.get('running', 0), 
                task_status.get('completed', 0),
                task_status.get('failed', 0)
            ]
        }
        
        df_status = pd.DataFrame(status_data_chart)
        fig_pie = px.pie(df_status, values='Count', names='Status',
                        title="Task Status Distribution",
                        color_discrete_map={
                            'Pending': '#ffc107',
                            'Running': '#17a2b8',
                            'Completed': '#28a745',
                            'Failed': '#dc3545'
                        })
        st.plotly_chart(fig_pie, use_container_width=True)
        
    else:
        st.info("Initialize the orchestrator to see analytics data")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #666;'>
        🤖 AiCan 2.0 - 80% AI Grind Workflow Dashboard | 
        Last updated: {} | 
        Status: {}
    </div>
    """.format(
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "🟢 Active" if st.session_state.orchestrator else "🔴 Inactive"
    ),
    unsafe_allow_html=True
)

# Auto-refresh logic
if st.session_state.auto_refresh:
    time.sleep(refresh_interval)
    st.rerun()