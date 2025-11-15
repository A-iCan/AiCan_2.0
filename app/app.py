#!/usr/bin/env python3
"""
AiCan 2.0 Demo - Streamlit App
A demo implementation of the 10→80→10 workflow with agents
"""

import os
import json
import uuid
import asyncio
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path

import streamlit as st
from dataclasses import dataclass

# Self-contained agent implementation for demo
from abc import ABC, abstractmethod
from typing import List, Optional
import uuid
from datetime import datetime

class Message:
    """Demo message format"""
    def __init__(self, content: str, role: str = "user"):
        self.id = str(uuid.uuid4())
        self.content = content
        self.role = role
        self.timestamp = datetime.now()

class AgentResponse:
    """Demo agent response format with support for multiple alternatives"""
    def __init__(self, message: Optional[Message] = None, completed: bool = False, metadata: dict = None, alternatives: List[Message] = None):
        self.message = message
        self.completed = completed
        self.metadata = metadata or {}
        self.alternatives = alternatives or []  # Top-3 alternative responses

class AgentContext:
    """Demo agent context"""
    def __init__(self, agent_id: str, session_id: Optional[str] = None):
        self.agent_id = agent_id
        self.session_id = session_id

class BaseAgent(ABC):
    """Demo base agent class"""
    
    def __init__(self, agent_id: str, name: str):
        self.agent_id = agent_id
        self.name = name
    
    @abstractmethod
    def validate_input(self, messages: List[Message], context: AgentContext) -> bool:
        pass
    
    @abstractmethod
    async def execute(self, messages: List[Message], context: AgentContext) -> AgentResponse:
        pass

# Page configuration
st.set_page_config(
    page_title="AiCan 2.0 Demo",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

@dataclass
class WorkflowStep:
    """Represents a step in the 10-80-10 workflow"""
    name: str
    phase: str  # "ideation", "planning", "execution", "review"
    percentage: int
    description: str
    completed: bool = False
    result: Optional[str] = None
    agent_used: Optional[str] = None

class DemoAgent(BaseAgent):
    """Demo agent implementation for the workflow"""

    def __init__(self, agent_id: str, name: str, role: str):
        self.agent_id = agent_id
        self.name = name
        self.role = role
        self.capabilities = ["analysis", "planning", "execution", "review"]

    def _calculate_delta(self, alt1: str, alt2: str) -> str:
        """Calculate and summarize differences between two alternatives"""
        # Simple heuristic-based delta analysis
        deltas = []

        # Length comparison
        len_diff = abs(len(alt1) - len(alt2))
        if len_diff > 50:
            deltas.append(f"📏 Length difference: {len_diff} characters")

        # Check for different keywords/approaches
        alt1_lower = alt1.lower()
        alt2_lower = alt2.lower()

        keywords_map = {
            "aggressive": "More aggressive approach",
            "conservative": "More conservative approach",
            "rapid": "Faster timeline",
            "thorough": "More thorough analysis",
            "minimal": "Minimal implementation",
            "comprehensive": "Comprehensive implementation"
        }

        for keyword, description in keywords_map.items():
            if keyword in alt1_lower and keyword not in alt2_lower:
                deltas.append(f"🔍 Alt 1: {description}")
            elif keyword in alt2_lower and keyword not in alt1_lower:
                deltas.append(f"🔍 Alt 2: {description}")

        if not deltas:
            deltas.append("📊 Similar approaches with different phrasings")

        return "\n".join(deltas)
    
    def validate_input(self, messages: List[Message], context: AgentContext) -> bool:
        return len(messages) > 0 and all(msg.content.strip() for msg in messages)
    
    async def execute(self, messages: List[Message], context: AgentContext) -> AgentResponse:
        """Execute agent task based on role - generates primary response + 2 alternatives"""
        input_text = messages[-1].content if messages else ""

        # Simulate processing time
        await asyncio.sleep(0.5)

        if self.role == "ideation":
            results = await self._ideation_phase(input_text)
        elif self.role == "planner":
            results = await self._planning_phase(input_text)
        elif self.role == "execution":
            results = await self._execution_phase(input_text)
        elif self.role == "review":
            results = await self._review_phase(input_text)
        else:
            results = [f"Processed: {input_text}"]

        # Ensure we have 3 alternatives (primary + 2 alternates)
        if len(results) < 3:
            results.extend([results[0]] * (3 - len(results)))

        # Primary response
        primary = Message(content=results[0], role="assistant")

        # Alternative responses
        alternatives = [Message(content=r, role="assistant") for r in results[1:3]]

        # Calculate delta between alternatives
        delta = self._calculate_delta(results[0], results[1])

        return AgentResponse(
            message=primary,
            completed=True,
            metadata={
                "agent": self.name,
                "role": self.role,
                "delta": delta,
                "total_alternatives": len(results)
            },
            alternatives=alternatives
        )
    
    async def _ideation_phase(self, input_text: str) -> List[str]:
        """Generate ideas and concepts (10% phase) - Returns 3 alternatives"""
        # Alternative 1: Comprehensive approach
        alt1 = [
            f"💡 Core concept: {input_text}",
            "🎯 Key objectives identified",
            "📋 Initial requirements gathered",
            "🔍 Problem space analyzed",
            "💭 Creative solutions brainstormed"
        ]

        # Alternative 2: Rapid approach
        alt2 = [
            f"⚡ Rapid concept: {input_text}",
            "🎯 Primary objective: Quick market validation",
            "📋 Minimal viable requirements",
            "🔍 Core problem identified",
            "💭 Fast-track solution proposed"
        ]

        # Alternative 3: Thorough approach
        alt3 = [
            f"🔬 Thorough analysis: {input_text}",
            "🎯 Comprehensive objectives mapped",
            "📋 Complete requirements specification",
            "🔍 Deep problem space exploration",
            "💭 Multiple solution paths evaluated"
        ]

        return ["\n".join(alt1), "\n".join(alt2), "\n".join(alt3)]
    
    async def _planning_phase(self, input_text: str) -> List[str]:
        """Create detailed plans and strategies (80% phase) - Returns 3 alternatives"""
        # Alternative 1: Comprehensive plan
        alt1 = f"""📊 **Detailed Planning Phase**

🔧 **Technical Architecture:**
- System design for: {input_text}
- Component breakdown and dependencies
- Data flow and integration points

📈 **Implementation Strategy:**
- Phase 1: Core functionality
- Phase 2: Feature expansion
- Phase 3: Optimization & testing

⚡ **Resource Allocation:**
- Development timeline: 4-6 weeks
- Team structure and responsibilities
- Risk assessment and mitigation

🎛️ **Quality Assurance:**
- Testing frameworks and coverage
- Performance benchmarks
- Security considerations"""

        # Alternative 2: Agile/Rapid plan
        alt2 = f"""⚡ **Rapid Planning Phase**

🔧 **Minimal Architecture:**
- Lean system for: {input_text}
- Core components only
- Direct integrations

📈 **Agile Strategy:**
- Sprint 1: MVP features
- Sprint 2: User feedback iteration
- Sprint 3: Polish & deploy

⚡ **Resource Allocation:**
- Development timeline: 2-3 weeks
- Small agile team
- Rapid risk mitigation

🎛️ **Quality Assurance:**
- Essential tests only
- Performance targets: Good enough
- Basic security audit"""

        # Alternative 3: Conservative plan
        alt3 = f"""🔒 **Conservative Planning Phase**

🔧 **Robust Architecture:**
- Enterprise design for: {input_text}
- Complete component mapping
- Redundant integration layers

📈 **Staged Strategy:**
- Phase 1: Foundation & security
- Phase 2: Core functionality
- Phase 3: Extended features
- Phase 4: Extensive testing

⚡ **Resource Allocation:**
- Development timeline: 8-12 weeks
- Full team with specialists
- Comprehensive risk management

🎛️ **Quality Assurance:**
- 95%+ test coverage
- Rigorous performance benchmarks
- Full security penetration testing"""

        return [alt1, alt2, alt3]
    
    async def _execution_phase(self, input_text: str) -> List[str]:
        """Execute the planned work (80% phase continued) - Returns 3 alternatives"""
        # Alternative 1: Standard execution
        alt1 = f"""⚙️ **Execution Phase Results**

✅ **Completed Tasks:**
- Core implementation of: {input_text}
- Unit tests with 95% coverage
- Integration with existing systems
- Performance optimization

📦 **Deliverables:**
- Production-ready code
- Documentation and API specs
- Deployment configurations
- Monitoring and alerting setup

📊 **Metrics:**
- Response time: <200ms
- Throughput: 1000+ req/sec
- Error rate: <0.1%
- Uptime: 99.9%"""

        # Alternative 2: Minimal execution
        alt2 = f"""⚡ **Minimal Execution Results**

✅ **Completed Tasks:**
- Core implementation of: {input_text}
- Essential tests (80% coverage)
- Basic system integration
- Minimal optimization

📦 **Deliverables:**
- Working MVP code
- Basic documentation
- Simple deployment config
- Basic monitoring

📊 **Metrics:**
- Response time: <500ms
- Throughput: 500+ req/sec
- Error rate: <1%
- Uptime: 99.5%"""

        # Alternative 3: Comprehensive execution
        alt3 = f"""🔧 **Comprehensive Execution Results**

✅ **Completed Tasks:**
- Full implementation of: {input_text}
- Extensive tests (98% coverage)
- Complete system integration
- Advanced performance optimization
- Security hardening

📦 **Deliverables:**
- Enterprise-grade code
- Complete documentation suite
- Advanced deployment pipeline
- Comprehensive monitoring & alerting
- Disaster recovery plan

📊 **Metrics:**
- Response time: <100ms
- Throughput: 5000+ req/sec
- Error rate: <0.01%
- Uptime: 99.99%"""

        return [alt1, alt2, alt3]
    
    async def _review_phase(self, input_text: str) -> List[str]:
        """Review and validate results (10% phase) - Returns 3 alternatives"""
        # Alternative 1: Standard review
        alt1 = f"""🔍 **Review & Validation Phase**

✅ **Quality Assessment:**
- Code review completed for: {input_text}
- All acceptance criteria met
- Security audit passed
- Performance benchmarks exceeded

📋 **Final Checklist:**
- ✅ Functionality tested
- ✅ Documentation updated
- ✅ Deployment verified
- ✅ Monitoring active

🎯 **Success Metrics:**
- Project goals achieved: 100%
- Quality score: 9.5/10
- Stakeholder satisfaction: Excellent
- Ready for production release"""

        # Alternative 2: Quick review
        alt2 = f"""⚡ **Quick Validation Phase**

✅ **Quality Assessment:**
- Basic review for: {input_text}
- Core criteria met
- Security check passed
- Performance acceptable

📋 **Final Checklist:**
- ✅ Core functionality works
- ✅ Essential docs present
- ✅ Deployment tested
- ✅ Basic monitoring active

🎯 **Success Metrics:**
- Core goals achieved: 100%
- Quality score: 8/10
- Stakeholder satisfaction: Good
- Ready for beta release"""

        # Alternative 3: Thorough review
        alt3 = f"""🔬 **Thorough Validation Phase**

✅ **Quality Assessment:**
- Comprehensive review for: {input_text}
- All criteria exceeded
- Full security penetration test passed
- Performance benchmarks surpassed

📋 **Final Checklist:**
- ✅ Complete functionality validated
- ✅ Comprehensive documentation
- ✅ Multi-environment deployment verified
- ✅ Advanced monitoring & alerting active
- ✅ Disaster recovery tested

🎯 **Success Metrics:**
- All goals achieved: 100%
- Quality score: 10/10
- Stakeholder satisfaction: Outstanding
- Production-ready with certifications"""

        return [alt1, alt2, alt3]

class WorkflowEngine:
    """Manages the 10-80-10 workflow execution"""
    
    def __init__(self):
        self.agents = {
            "ideation": DemoAgent("ideation-1", "Ideation Agent", "ideation"),
            "planner": DemoAgent("planner-1", "Planning Agent", "planner"),
            "executor": DemoAgent("executor-1", "Execution Agent", "execution"),
            "reviewer": DemoAgent("reviewer-1", "Review Agent", "review")
        }
        
        self.workflow_steps = [
            WorkflowStep("Ideation", "ideation", 10, "Generate ideas and concepts"),
            WorkflowStep("Planning", "planning", 40, "Create detailed plans and strategies"),
            WorkflowStep("Execution", "execution", 40, "Execute the planned work"),
            WorkflowStep("Review", "review", 10, "Review and validate results")
        ]
    
    async def execute_workflow(self, task_description: str, autopilot: bool = False) -> Dict[str, Any]:
        """Execute the complete 10-80-10 workflow"""
        workflow_id = str(uuid.uuid4())
        results = {
            "workflow_id": workflow_id,
            "task_description": task_description,
            "timestamp": datetime.now().isoformat(),
            "autopilot_mode": autopilot,
            "steps": [],
            "total_duration": 0,
            "status": "running"
        }
        
        progress_container = st.container()
        
        for i, step in enumerate(self.workflow_steps):
            with progress_container:
                st.write(f"### {step.name} Phase ({step.percentage}%)")
                
                if not autopilot:
                    if st.button(f"Execute {step.name}", key=f"exec_{i}"):
                        await self._execute_step(step, task_description, results)
                else:
                    await self._execute_step(step, task_description, results)
                
                if step.completed:
                    st.success(f"✅ {step.name} completed")
                    if step.result:
                        # Display alternatives side-by-side
                        st.markdown("#### 📊 Primary Response")
                        st.text_area(f"Primary {step.name} Result", step.result, height=200, key=f"result_{i}")

                        # Get alternatives from results if available
                        step_data = next((s for s in results.get("steps", []) if s["name"] == step.name), None)
                        if step_data and step_data.get("alternatives"):
                            with st.expander("🔀 View Alternative Approaches (Top-3)"):
                                # Display alternatives
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.markdown("**Alternative 2**")
                                    st.text_area("Alt 2", step_data["alternatives"][0], height=200, key=f"alt1_{i}")
                                with col2:
                                    st.markdown("**Alternative 3**")
                                    st.text_area("Alt 3", step_data["alternatives"][1], height=200, key=f"alt2_{i}")

                                # Display delta analysis
                                st.markdown("**🔍 Delta Analysis (Primary vs Alt 2)**")
                                st.info(step_data.get("delta", "No delta available"))
        
        if all(step.completed for step in self.workflow_steps):
            results["status"] = "completed"
            st.success("🎉 Workflow completed successfully!")
        
        return results
    
    async def _execute_step(self, step: WorkflowStep, task_description: str, results: Dict[str, Any]):
        """Execute a single workflow step"""
        start_time = datetime.now()
        
        # Get appropriate agent
        if step.phase == "ideation":
            agent = self.agents["ideation"]
        elif step.phase == "planning":
            agent = self.agents["planner"]
        elif step.phase == "execution":
            agent = self.agents["executor"]
        else:  # review
            agent = self.agents["reviewer"]
        
        # Execute agent
        message = Message(content=task_description)
        context = AgentContext(agent_id=agent.agent_id)
        
        with st.spinner(f"🤖 {agent.name} is working..."):
            response = await agent.execute([message], context)
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Update step
        step.completed = True
        step.result = response.message.content if response.message else "No result"
        step.agent_used = agent.name

        # Extract alternatives
        alternatives = [alt.content for alt in response.alternatives] if response.alternatives else []
        delta = response.metadata.get("delta", "No delta available")

        # Update results
        step_result = {
            "name": step.name,
            "phase": step.phase,
            "percentage": step.percentage,
            "agent": agent.name,
            "duration": duration,
            "result": step.result,
            "alternatives": alternatives,
            "delta": delta,
            "timestamp": end_time.isoformat()
        }
        results["steps"].append(step_result)
        results["total_duration"] += duration

def save_workflow_run(results: Dict[str, Any]) -> str:
    """Save workflow results to runs directory"""
    runs_dir = Path(__file__).parent.parent / "runs"
    runs_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"run_{timestamp}_{results['workflow_id'][:8]}.json"
    filepath = runs_dir / filename
    
    with open(filepath, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    return str(filepath)

def load_workflow_runs() -> List[Dict[str, Any]]:
    """Load all workflow runs from runs directory"""
    runs_dir = Path(__file__).parent.parent / "runs"
    if not runs_dir.exists():
        return []
    
    runs = []
    for file_path in runs_dir.glob("run_*.json"):
        try:
            with open(file_path, 'r') as f:
                run_data = json.load(f)
                runs.append(run_data)
        except Exception as e:
            st.error(f"Error loading {file_path}: {e}")
    
    return sorted(runs, key=lambda x: x.get('timestamp', ''), reverse=True)

def create_seed_run():
    """Create a seed run example"""
    seed_run = {
        "workflow_id": "seed-example-001",
        "task_description": "Build a customer analytics dashboard",
        "timestamp": "2024-01-10T14:30:00",
        "autopilot_mode": True,
        "status": "completed",
        "total_duration": 12.5,
        "steps": [
            {
                "name": "Ideation",
                "phase": "ideation",
                "percentage": 10,
                "agent": "Ideation Agent",
                "duration": 1.2,
                "result": "💡 Core concept: Build a customer analytics dashboard\n🎯 Key objectives identified\n📋 Initial requirements gathered\n🔍 Problem space analyzed\n💭 Creative solutions brainstormed",
                "alternatives": [
                    "⚡ Rapid concept: Build a customer analytics dashboard\n🎯 Primary objective: Quick market validation\n📋 Minimal viable requirements\n🔍 Core problem identified\n💭 Fast-track solution proposed",
                    "🔬 Thorough analysis: Build a customer analytics dashboard\n🎯 Comprehensive objectives mapped\n📋 Complete requirements specification\n🔍 Deep problem space exploration\n💭 Multiple solution paths evaluated"
                ],
                "delta": "📊 Similar approaches with different phrasings",
                "timestamp": "2024-01-10T14:30:01"
            },
            {
                "name": "Planning",
                "phase": "planning",
                "percentage": 40,
                "agent": "Planning Agent",
                "duration": 5.1,
                "result": "📊 **Detailed Planning Phase**\n\n🔧 **Technical Architecture:**\n- System design for: Build a customer analytics dashboard\n- Component breakdown and dependencies\n- Data flow and integration points\n\n📈 **Implementation Strategy:**\n- Phase 1: Core functionality\n- Phase 2: Feature expansion\n- Phase 3: Optimization & testing",
                "alternatives": [
                    "⚡ **Rapid Planning Phase**\n\n🔧 **Minimal Architecture:**\n- Lean system for: Build a customer analytics dashboard\n- Core components only\n- Direct integrations",
                    "🔒 **Conservative Planning Phase**\n\n🔧 **Robust Architecture:**\n- Enterprise design for: Build a customer analytics dashboard\n- Complete component mapping\n- Redundant integration layers"
                ],
                "delta": "📏 Length difference: 156 characters\n🔍 Alt 2: More conservative approach",
                "timestamp": "2024-01-10T14:30:06"
            },
            {
                "name": "Execution",
                "phase": "execution",
                "percentage": 40,
                "agent": "Execution Agent",
                "duration": 5.8,
                "result": "⚙️ **Execution Phase Results**\n\n✅ **Completed Tasks:**\n- Core implementation of: Build a customer analytics dashboard\n- Unit tests with 95% coverage\n- Integration with existing systems\n- Performance optimization",
                "alternatives": [
                    "⚡ **Minimal Execution Results**\n\n✅ **Completed Tasks:**\n- Core implementation of: Build a customer analytics dashboard\n- Essential tests (80% coverage)\n- Basic system integration\n- Minimal optimization",
                    "🔧 **Comprehensive Execution Results**\n\n✅ **Completed Tasks:**\n- Full implementation of: Build a customer analytics dashboard\n- Extensive tests (98% coverage)\n- Complete system integration\n- Advanced performance optimization\n- Security hardening"
                ],
                "delta": "📏 Length difference: 89 characters\n🔍 Alt 2: More comprehensive approach",
                "timestamp": "2024-01-10T14:30:12"
            },
            {
                "name": "Review",
                "phase": "review",
                "percentage": 10,
                "agent": "Review Agent",
                "duration": 0.4,
                "result": "🔍 **Review & Validation Phase**\n\n✅ **Quality Assessment:**\n- Code review completed for: Build a customer analytics dashboard\n- All acceptance criteria met\n- Security audit passed\n- Performance benchmarks exceeded",
                "alternatives": [
                    "⚡ **Quick Validation Phase**\n\n✅ **Quality Assessment:**\n- Basic review for: Build a customer analytics dashboard\n- Core criteria met\n- Security check passed\n- Performance acceptable",
                    "🔬 **Thorough Validation Phase**\n\n✅ **Quality Assessment:**\n- Comprehensive review for: Build a customer analytics dashboard\n- All criteria exceeded\n- Full security penetration test passed\n- Performance benchmarks surpassed"
                ],
                "delta": "📊 Similar approaches with different phrasings",
                "timestamp": "2024-01-10T14:30:12"
            }
        ]
    }
    
    runs_dir = Path(__file__).parent.parent / "runs"
    runs_dir.mkdir(exist_ok=True)
    
    seed_file = runs_dir / "run_seed_example.json"
    if not seed_file.exists():
        with open(seed_file, 'w') as f:
            json.dump(seed_run, f, indent=2)

def main():
    """Main Streamlit application"""
    
    # Create seed run if it doesn't exist
    create_seed_run()
    
    st.title("🤖 AiCan 2.0 Demo")
    st.markdown("**10→80→10 Workflow System with Intelligent Agents**")
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Autopilot toggle
        autopilot = st.toggle("🚁 Autopilot Mode", 
                            help="When enabled, the workflow runs automatically through all phases")
        
        st.markdown("---")
        st.header("📊 Workflow Phases")
        st.markdown("""
        **Ideation (10%)** - Generate ideas and concepts
        
        **Planning (40%)** - Create detailed strategies
        
        **Execution (40%)** - Build and implement
        
        **Review (10%)** - Validate and finalize
        """)
        
        st.markdown("---")
        st.header("🤖 Available Agents")
        st.markdown("""
        - **Ideation Agent** - Brainstorming & concept generation
        - **Planning Agent** - Strategic planning & architecture
        - **Execution Agent** - Implementation & development
        - **Review Agent** - Quality assurance & validation
        """)
    
    # Main content tabs
    tab1, tab2, tab3 = st.tabs(["🚀 New Workflow", "📁 Saved Runs", "📋 About"])
    
    with tab1:
        st.header("🚀 Start New Workflow")
        
        # Task input
        task_description = st.text_area(
            "📝 Describe your task or project:",
            placeholder="e.g., Build a customer analytics dashboard, Create a mobile app for food delivery, Design a machine learning pipeline...",
            height=100
        )
        
        if st.button("▶️ Start Workflow", disabled=not task_description.strip()):
            if task_description.strip():
                st.markdown("---")
                
                # Initialize workflow engine
                engine = WorkflowEngine()
                
                # Execute workflow
                results = asyncio.run(engine.execute_workflow(task_description, autopilot))
                
                # Save results
                if results.get("status") == "completed":
                    filepath = save_workflow_run(results)
                    st.success(f"💾 Workflow saved to: {Path(filepath).name}")
                    
                    # Download button
                    with open(filepath, 'r') as f:
                        st.download_button(
                            label="📥 Download Results",
                            data=f.read(),
                            file_name=Path(filepath).name,
                            mime="application/json"
                        )
    
    with tab2:
        st.header("📁 Saved Workflow Runs")
        
        runs = load_workflow_runs()
        
        if not runs:
            st.info("No saved runs found. Complete a workflow to see results here.")
        else:
            for i, run in enumerate(runs):
                with st.expander(f"📋 {run.get('task_description', 'Unknown Task')} - {run.get('timestamp', 'Unknown Time')[:10]}"):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.metric("Status", run.get('status', 'unknown').title())
                    with col2:
                        st.metric("Duration", f"{run.get('total_duration', 0):.1f}s")
                    with col3:
                        st.metric("Autopilot", "Yes" if run.get('autopilot_mode') else "No")
                    
                    st.markdown("**Steps Completed:**")
                    for step in run.get('steps', []):
                        st.markdown(f"- ✅ {step['name']} ({step['percentage']}%) - {step['agent']}")
                    
                    # Download button for individual run
                    run_json = json.dumps(run, indent=2, default=str)
                    st.download_button(
                        label="📥 Download Run",
                        data=run_json,
                        file_name=f"run_{run.get('workflow_id', 'unknown')}.json",
                        mime="application/json",
                        key=f"download_{i}"
                    )
    
    with tab3:
        st.header("📋 About AiCan 2.0 Demo")
        
        st.markdown("""
        ### 🎯 What is the 10→80→10 Workflow?
        
        The **10→80→10 workflow** is an efficient approach to project execution:
        
        - **10% Ideation**: Quick brainstorming and concept generation
        - **80% Execution**: Focused implementation and development (split into Planning 40% + Execution 40%)
        - **10% Review**: Quality assurance and final validation
        
        ### 🤖 Intelligent Agents
        
        Each phase is handled by specialized AI agents:
        
        - **Ideation Agent**: Generates creative concepts and identifies key objectives
        - **Planning Agent**: Creates detailed technical architecture and implementation strategies  
        - **Execution Agent**: Performs the actual implementation and development work
        - **Review Agent**: Conducts quality assessment and final validation
        
        ### 🚁 Autopilot Mode
        
        When enabled, Autopilot mode automatically executes the entire workflow without manual intervention,
        perfect for rapid prototyping and demonstration purposes.
        
        ### 💾 Run Management
        
        All workflow executions are automatically saved with:
        - Complete step-by-step results
        - Timing and performance metrics
        - Agent assignments and outputs
        - Downloadable JSON format for external analysis
        
        ### 🔧 Technical Stack
        
        - **Frontend**: Streamlit for interactive web interface
        - **Backend**: AiCan 2.0 agent system with async processing
        - **Storage**: Local JSON files for run persistence
        - **Agents**: Modular agent architecture with standardized protocols
        """)
        
        st.markdown("---")
        st.markdown("*Built with ❤️ using AiCan 2.0 and Streamlit*")

if __name__ == "__main__":
    main()