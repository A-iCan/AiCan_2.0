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
    """Demo agent response format with alternates support"""
    def __init__(self, message: Optional[Message] = None, completed: bool = False, metadata: dict = None, alternates: Optional[List[Message]] = None, delta_summary: Optional[str] = None):
        self.message = message  # Primary response
        self.completed = completed
        self.metadata = metadata or {}
        self.alternates = alternates or []  # Alternative responses
        self.delta_summary = delta_summary  # Summary of differences between alternates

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
    
    def validate_input(self, messages: List[Message], context: AgentContext) -> bool:
        return len(messages) > 0 and all(msg.content.strip() for msg in messages)
    
    async def execute(self, messages: List[Message], context: AgentContext) -> AgentResponse:
        """Execute agent task based on role with alternates generation"""
        input_text = messages[-1].content if messages else ""

        # Simulate processing time
        await asyncio.sleep(0.5)

        # Generate primary result and 2 alternates (total 3 options)
        if self.role == "ideation":
            results = await self._ideation_phase(input_text)
        elif self.role == "planner":
            results = await self._planning_phase(input_text)
        elif self.role == "execution":
            results = await self._execution_phase(input_text)
        elif self.role == "review":
            results = await self._review_phase(input_text)
        else:
            results = [f"Processed: {input_text}"] * 3

        # Create message objects for primary and alternates
        primary_msg = Message(content=results[0], role="assistant")
        alternate_msgs = [Message(content=results[i], role="assistant") for i in range(1, len(results))]

        # Calculate delta between alternates
        delta_summary = self._calculate_delta(results)

        return AgentResponse(
            message=primary_msg,
            completed=True,
            metadata={"agent": self.name, "role": self.role},
            alternates=alternate_msgs,
            delta_summary=delta_summary
        )
    
    def _calculate_delta(self, results: List[str]) -> str:
        """Calculate and summarize differences between alternates"""
        if len(results) < 2:
            return "No alternates to compare"

        # Simple delta analysis based on length and key differences
        deltas = []

        for i in range(1, len(results)):
            len_diff = len(results[i]) - len(results[0])
            comparison = "longer" if len_diff > 0 else "shorter" if len_diff < 0 else "similar length"

            # Identify key differences (simple word-based analysis)
            words_primary = set(results[0].lower().split())
            words_alternate = set(results[i].lower().split())
            unique_to_alternate = words_alternate - words_primary

            key_diffs = ", ".join(list(unique_to_alternate)[:5]) if unique_to_alternate else "similar content"

            deltas.append(f"**Alternative {i}**: {comparison} ({len_diff:+d} chars), emphasizes: {key_diffs}")

        return "\n".join(deltas)

    async def _ideation_phase(self, input_text: str) -> List[str]:
        """Generate ideas and concepts (10% phase) - returns 3 alternates"""

        # Alternative 1: Broad exploration approach
        alt1 = [
            f"💡 Core concept: {input_text}",
            "🎯 Key objectives identified",
            "📋 Initial requirements gathered",
            "🔍 Problem space analyzed",
            "💭 Creative solutions brainstormed"
        ]

        # Alternative 2: Technical focus
        alt2 = [
            f"💡 Core concept: {input_text}",
            "⚙️ Technical requirements scoped",
            "🔬 Technology stack evaluated",
            "📐 Architectural patterns considered",
            "🚀 Implementation approaches identified"
        ]

        # Alternative 3: User-centric approach
        alt3 = [
            f"💡 Core concept: {input_text}",
            "👥 User personas defined",
            "🎨 User experience priorities set",
            "📊 Success metrics established",
            "🔄 Feedback loops planned"
        ]

        return ["\n".join(alt1), "\n".join(alt2), "\n".join(alt3)]
    
    async def _planning_phase(self, input_text: str) -> List[str]:
        """Create detailed plans and strategies (80% phase) - returns 3 alternates"""

        # Alternative 1: Waterfall approach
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

        # Alternative 2: Agile/Sprint approach
        alt2 = f"""📊 **Agile Planning Phase**

🏃 **Sprint Structure:**
- Sprint planning for: {input_text}
- 2-week sprint cycles
- Daily standups and retrospectives

📋 **Backlog Prioritization:**
- Sprint 1: MVP features
- Sprint 2: User feedback integration
- Sprint 3: Performance optimization

👥 **Team Organization:**
- Cross-functional teams
- Continuous deployment pipeline
- Pair programming sessions

✅ **Definition of Done:**
- Code review approved
- Test coverage > 80%
- Deployed to staging"""

        # Alternative 3: Lean/MVP approach
        alt3 = f"""📊 **Lean MVP Planning**

🎯 **Core Hypothesis:**
- Minimum viable solution for: {input_text}
- Validate core assumptions first
- Build-measure-learn cycle

🔬 **Experimentation Plan:**
- Week 1: Prototype & user testing
- Week 2: Iterate based on feedback
- Week 3: Scale what works

💡 **Resource Optimization:**
- Start with smallest team
- Leverage existing tools/libraries
- Focus on critical path only

📊 **Success Metrics:**
- User engagement rate
- Time to value
- Cost per acquisition"""

        return [alt1, alt2, alt3]
    
    async def _execution_phase(self, input_text: str) -> List[str]:
        """Execute the planned work (80% phase continued) - returns 3 alternates"""

        # Alternative 1: Full-featured implementation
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

        # Alternative 2: MVP-focused execution
        alt2 = f"""⚙️ **MVP Execution Results**

✅ **Core Features Delivered:**
- Essential functionality for: {input_text}
- Critical path tested (80% coverage)
- Basic monitoring implemented
- Fast iteration capability maintained

📦 **Quick Wins:**
- Working prototype deployed
- User feedback collection ready
- A/B testing framework active
- Rapid rollback capability

📊 **Initial Metrics:**
- Time to market: 2 weeks
- User acquisition: Growing
- Iteration cycle: <48 hours
- Learning velocity: High"""

        # Alternative 3: Enterprise-grade execution
        alt3 = f"""⚙️ **Enterprise Execution**

✅ **Production Excellence:**
- Full implementation of: {input_text}
- Comprehensive test coverage (98%)
- Multi-region deployment
- Advanced security hardening

📦 **Enterprise Features:**
- RBAC and audit logging
- Disaster recovery procedures
- SLA compliance monitoring
- 24/7 support documentation

📊 **Enterprise Metrics:**
- Response time: <100ms (P99)
- Throughput: 10,000+ req/sec
- Error rate: <0.01%
- Uptime SLA: 99.99%"""

        return [alt1, alt2, alt3]
    
    async def _review_phase(self, input_text: str) -> List[str]:
        """Review and validate results (10% phase) - returns 3 alternates"""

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

        # Alternative 2: Critical issues focus
        alt2 = f"""🔍 **Critical Review Findings**

⚠️ **Issues Identified:**
- Review of: {input_text}
- 3 medium-priority bugs found
- Performance optimization needed
- Documentation gaps identified

📋 **Remediation Plan:**
- 🔴 Fix security vulnerability (P0)
- 🟡 Optimize slow queries (P1)
- 🟢 Add missing API docs (P2)
- ✅ Re-test after fixes

🎯 **Risk Assessment:**
- Project goals: 85% complete
- Quality score: 7.5/10
- Additional sprint recommended
- Partial deployment possible"""

        # Alternative 3: Innovation highlights
        alt3 = f"""🔍 **Innovation Review**

🌟 **Exceptional Outcomes:**
- Innovative solution for: {input_text}
- Patent-worthy approach identified
- 40% better than baseline
- Industry best practices exceeded

📋 **Achievements:**
- ✅ Novel architecture implemented
- ✅ Breakthrough performance
- ✅ Open-source contribution ready
- ✅ Case study material prepared

🎯 **Impact Metrics:**
- Innovation score: 9.8/10
- Competitive advantage: High
- Reusability potential: Excellent
- Ready for showcase launch"""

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
                        # Display primary result and alternates
                        st.subheader(f"{step.name} - Primary Result")
                        st.text_area("Primary Response", step.result, height=200, key=f"result_primary_{i}")

                        # Display alternates if available
                        if hasattr(step, 'alternates') and step.alternates:
                            with st.expander(f"🔀 View {len(step.alternates)} Alternative Approaches"):
                                # Display alternates side by side
                                cols = st.columns(len(step.alternates))
                                for idx, (col, alt) in enumerate(zip(cols, step.alternates)):
                                    with col:
                                        st.markdown(f"**Alternative {idx + 1}**")
                                        st.text_area(f"Alt {idx + 1}", alt, height=200, key=f"alt_{i}_{idx}", label_visibility="collapsed")

                                # Display delta analysis
                                if hasattr(step, 'delta_summary') and step.delta_summary:
                                    st.markdown("---")
                                    st.markdown("**🔍 Differences Between Alternatives:**")
                                    st.markdown(step.delta_summary)
        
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

        # Store alternates and delta summary
        step.alternates = [alt.content for alt in response.alternates] if response.alternates else []
        step.delta_summary = response.delta_summary if hasattr(response, 'delta_summary') else None

        # Update results
        step_result = {
            "name": step.name,
            "phase": step.phase,
            "percentage": step.percentage,
            "agent": agent.name,
            "duration": duration,
            "result": step.result,
            "alternates": step.alternates,
            "delta_summary": step.delta_summary,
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
                "alternates": [
                    "💡 Core concept: Build a customer analytics dashboard\n⚙️ Technical requirements scoped\n🔬 Technology stack evaluated\n📐 Architectural patterns considered\n🚀 Implementation approaches identified",
                    "💡 Core concept: Build a customer analytics dashboard\n👥 User personas defined\n🎨 User experience priorities set\n📊 Success metrics established\n🔄 Feedback loops planned"
                ],
                "delta_summary": "**Alternative 1**: longer (+78 chars), emphasizes: stack, evaluated, approaches, patterns, architectural\n**Alternative 2**: longer (+67 chars), emphasizes: user, personas, loops, experience, priorities",
                "timestamp": "2024-01-10T14:30:01"
            },
            {
                "name": "Planning",
                "phase": "planning",
                "percentage": 40,
                "agent": "Planning Agent",
                "duration": 5.1,
                "result": "📊 **Detailed Planning Phase**\n\n🔧 **Technical Architecture:**\n- System design for: Build a customer analytics dashboard\n- Component breakdown and dependencies\n- Data flow and integration points\n\n📈 **Implementation Strategy:**\n- Phase 1: Core functionality\n- Phase 2: Feature expansion\n- Phase 3: Optimization & testing",
                "alternates": [],
                "delta_summary": "",
                "timestamp": "2024-01-10T14:30:06"
            },
            {
                "name": "Execution",
                "phase": "execution",
                "percentage": 40,
                "agent": "Execution Agent",
                "duration": 5.8,
                "result": "⚙️ **Execution Phase Results**\n\n✅ **Completed Tasks:**\n- Core implementation of: Build a customer analytics dashboard\n- Unit tests with 95% coverage\n- Integration with existing systems\n- Performance optimization",
                "alternates": [],
                "delta_summary": "",
                "timestamp": "2024-01-10T14:30:12"
            },
            {
                "name": "Review",
                "phase": "review",
                "percentage": 10,
                "agent": "Review Agent",
                "duration": 0.4,
                "result": "🔍 **Review & Validation Phase**\n\n✅ **Quality Assessment:**\n- Code review completed for: Build a customer analytics dashboard\n- All acceptance criteria met\n- Security audit passed\n- Performance benchmarks exceeded",
                "alternates": [],
                "delta_summary": "",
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
    tab1, tab2, tab3, tab4 = st.tabs(["🚀 New Workflow", "📁 Saved Runs", "📋 About", "📬 Contact Us"])
    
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

    with tab4:
        st.header("📬 Contact Us")

        with st.form(key="contact_form"):
            name = st.text_input("Name", placeholder="Your name")
            email = st.text_input("Email", placeholder="Your email")
            message = st.text_area("Message", placeholder="Your message", height=150)

            submit_button = st.form_submit_button(label="Submit")

            if submit_button:
                if name and email and message:
                    filepath = save_contact_submission(name, email, message)
                    st.success(
                        f"Thank you for your message! Your submission has been saved to: {Path(filepath).name}"
                    )
                else:
                    st.error("Please fill out all fields before submitting.")


def save_contact_submission(name: str, email: str, message: str) -> str:
    """Save contact form submission to submissions directory"""
    submissions_dir = Path(__file__).parent.parent / "submissions"
    submissions_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    submission_id = str(uuid.uuid4())[:8]
    filename = f"submission_{timestamp}_{submission_id}.json"
    filepath = submissions_dir / filename

    submission_data = {
        "id": submission_id,
        "name": name,
        "email": email,
        "message": message,
        "timestamp": datetime.now().isoformat(),
    }

    with open(filepath, "w") as f:
        json.dump(submission_data, f, indent=2)

    return str(filepath)


if __name__ == "__main__":
    main()