#!/usr/bin/env python3
"""
AiCan 2.0 Demo - Streamlit App
A demo implementation of the 10→80→10 workflow with agents
"""

import asyncio
import json
import os
import sys
import uuid
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

# Self-contained agent implementation for demo
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
import random

import streamlit as st

def get_card_value(card: str, strategy: str = "hi-lo") -> int:
    """Returns the card counting value for a given card."""
    if strategy == "hi-lo":
        if card in ["2", "3", "4", "5", "6"]:
            return 1
        elif card in ["10", "J", "Q", "K", "A"]:
            return -1
        else:
            return 0
    elif strategy == "wong-halves":
        if card in ["2", "7"]:
            return 0.5
        elif card in ["3", "4", "6"]:
            return 1
        elif card == "5":
            return 1.5
        elif card == "8":
            return 0
        elif card == "9":
            return -0.5
        else: # 10, J, Q, K, A
            return -1


def simulate_hand(
    deck: List[str], penetration: float
) -> tuple[List[str], int, int, int]:
    """
    Simulates a single hand of blackjack, returning the updated deck,
    the running count for the hand, and the number of cards dealt.
    """
    num_decks = 8
    total_cards = num_decks * 52
    cards_to_deal = int(total_cards * penetration)

    if len(deck) < cards_to_deal:
        # Not enough cards to continue, reshuffle
        deck = create_deck(num_decks)
        random.shuffle(deck)

    dealt_cards = 0
    running_count_hilo = 0
    running_count_wong = 0

    # Simulate dealing a hand (e.g., 2 cards for player, 2 for dealer)
    for _ in range(4):
        if not deck:
            break
        card = deck.pop()
        running_count_hilo += get_card_value(card, "hi-lo")
        running_count_wong += get_card_value(card, "wong-halves")
        dealt_cards += 1

    return deck, running_count_hilo, running_count_wong, dealt_cards


def run_simulation_for_penetration(
    penetration: float, num_hands: int
) -> Dict[str, float]:
    """
    Runs the simulation for a given penetration level and returns the MAE.
    """
    num_decks = 8
    deck = create_deck(num_decks)
    random.shuffle(deck)

    running_count_hilo = 0
    running_count_wong = 0
    total_cards_dealt = 0
    true_count_errors = []

    for _ in range(num_hands):
        deck, hand_hilo, hand_wong, cards_dealt = simulate_hand(deck, penetration)
        running_count_hilo += hand_hilo
        running_count_wong += hand_wong
        total_cards_dealt += cards_dealt

        decks_remaining = (len(deck)) / 52
        if decks_remaining > 0:
            true_count_hilo = running_count_hilo / decks_remaining
            true_count_wong = running_count_wong / decks_remaining
            true_count_errors.append(abs(true_count_hilo - true_count_wong))

    mae = sum(true_count_errors) / len(true_count_errors) if true_count_errors else 0

    return {"penetration": penetration, "true_count_mae": mae}


def create_deck(num_decks: int) -> List[str]:
    """Creates a deck of cards."""
    ranks = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
    suits = ["H", "D", "C", "S"]
    deck = [rank for rank in ranks for _ in range(4 * num_decks)]
    return deck

def run_phase3_suite3_simulation() -> Dict[str, List[Dict[str, float]]]:
    """
    Executes Phase 3 Suite 3 (Penetration): Simulates 20,000 hands at
    50%, 65%, 75%, 85% penetration levels. Calculates true count MAE for each.
    Validates Gate 3.1: MAE <= 0.15 all levels.
    """
    penetration_levels = [0.50, 0.65, 0.75, 0.85]
    num_hands = 20000
    results = []

    for pen in penetration_levels:
        result = run_simulation_for_penetration(pen, num_hands)
        result["gate_3_1_passed"] = result["true_count_mae"] <= 0.15
        results.append(result)

    output = {"phase3_suite3_results": results}

    # Save to file
    with open("phase3-results-suite3.json", "w") as f:
        json.dump(output, f, indent=2)

    return output


class Message:
    """Demo message format"""

    def __init__(self, content: str, role: str = "user"):
        self.id = str(uuid.uuid4())
        self.content = content
        self.role = role
        self.timestamp = datetime.now()


class AgentResponse:
    """Demo agent response format"""

    def __init__(
        self, message: Optional[Message] = None, completed: bool = False, metadata: dict = None
    ):
        self.message = message
        self.completed = completed
        self.metadata = metadata or {}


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
    page_title="AiCan 2.0 Demo", page_icon="🤖", layout="wide", initial_sidebar_state="expanded"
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
        """Execute agent task based on role"""
        input_text = messages[-1].content if messages else ""

        # Simulate processing time
        await asyncio.sleep(0.5)

        if self.role == "ideation":
            result = await self._ideation_phase(input_text)
        elif self.role == "planner":
            result = await self._planning_phase(input_text)
        elif self.role == "execution":
            result = await self._execution_phase(input_text)
        elif self.role == "review":
            result = await self._review_phase(input_text)
        else:
            result = f"Processed: {input_text}"

        return AgentResponse(
            message=Message(content=result, role="assistant"),
            completed=True,
            metadata={"agent": self.name, "role": self.role},
        )

    async def _ideation_phase(self, input_text: str) -> str:
        """Generate ideas and concepts (10% phase)"""
        ideas = [
            f"💡 Core concept: {input_text}",
            "🎯 Key objectives identified",
            "📋 Initial requirements gathered",
            "🔍 Problem space analyzed",
            "💭 Creative solutions brainstormed",
        ]
        return "\n".join(ideas)

    async def _planning_phase(self, input_text: str) -> str:
        """Create detailed plans and strategies (80% phase)"""
        plan = f"""📊 **Detailed Planning Phase**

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
        return plan

    async def _execution_phase(self, input_text: str) -> str:
        """Execute the planned work (80% phase continued)"""
        execution = f"""⚙️ **Execution Phase Results**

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
        return execution

    async def _review_phase(self, input_text: str) -> str:
        """Review and validate results (10% phase)"""
        review = f"""🔍 **Review & Validation Phase**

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
        return review


class WorkflowEngine:
    """Manages the 10-80-10 workflow execution"""

    def __init__(self):
        self.agents = {
            "ideation": DemoAgent("ideation-1", "Ideation Agent", "ideation"),
            "planner": DemoAgent("planner-1", "Planning Agent", "planner"),
            "executor": DemoAgent("executor-1", "Execution Agent", "execution"),
            "reviewer": DemoAgent("reviewer-1", "Review Agent", "review"),
        }

        self.workflow_steps = [
            WorkflowStep("Ideation", "ideation", 10, "Generate ideas and concepts"),
            WorkflowStep("Planning", "planning", 40, "Create detailed plans and strategies"),
            WorkflowStep("Execution", "execution", 40, "Execute the planned work"),
            WorkflowStep("Review", "review", 10, "Review and validate results"),
        ]

    async def execute_workflow(
        self, task_description: str, autopilot: bool = False
    ) -> Dict[str, Any]:
        """Execute the complete 10-80-10 workflow"""
        workflow_id = str(uuid.uuid4())
        results = {
            "workflow_id": workflow_id,
            "task_description": task_description,
            "timestamp": datetime.now().isoformat(),
            "autopilot_mode": autopilot,
            "steps": [],
            "total_duration": 0,
            "status": "running",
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
                        st.text_area(
                            f"{step.name} Results", step.result, height=200, key=f"result_{i}"
                        )

        if all(step.completed for step in self.workflow_steps):
            results["status"] = "completed"
            st.success("🎉 Workflow completed successfully!")

        return results

    async def _execute_step(
        self, step: WorkflowStep, task_description: str, results: Dict[str, Any]
    ):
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

        # Update results
        step_result = {
            "name": step.name,
            "phase": step.phase,
            "percentage": step.percentage,
            "agent": agent.name,
            "duration": duration,
            "result": step.result,
            "timestamp": end_time.isoformat(),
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

    with open(filepath, "w") as f:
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
            with open(file_path, "r") as f:
                run_data = json.load(f)
                runs.append(run_data)
        except Exception as e:
            st.error(f"Error loading {file_path}: {e}")

    return sorted(runs, key=lambda x: x.get("timestamp", ""), reverse=True)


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
                "timestamp": "2024-01-10T14:30:01",
            },
            {
                "name": "Planning",
                "phase": "planning",
                "percentage": 40,
                "agent": "Planning Agent",
                "duration": 5.1,
                "result": "📊 **Detailed Planning Phase**\n\n🔧 **Technical Architecture:**\n- System design for: Build a customer analytics dashboard\n- Component breakdown and dependencies\n- Data flow and integration points\n\n📈 **Implementation Strategy:**\n- Phase 1: Core functionality\n- Phase 2: Feature expansion\n- Phase 3: Optimization & testing",
                "timestamp": "2024-01-10T14:30:06",
            },
            {
                "name": "Execution",
                "phase": "execution",
                "percentage": 40,
                "agent": "Execution Agent",
                "duration": 5.8,
                "result": "⚙️ **Execution Phase Results**\n\n✅ **Completed Tasks:**\n- Core implementation of: Build a customer analytics dashboard\n- Unit tests with 95% coverage\n- Integration with existing systems\n- Performance optimization",
                "timestamp": "2024-01-10T14:30:12",
            },
            {
                "name": "Review",
                "phase": "review",
                "percentage": 10,
                "agent": "Review Agent",
                "duration": 0.4,
                "result": "🔍 **Review & Validation Phase**\n\n✅ **Quality Assessment:**\n- Code review completed for: Build a customer analytics dashboard\n- All acceptance criteria met\n- Security audit passed\n- Performance benchmarks exceeded",
                "timestamp": "2024-01-10T14:30:12",
            },
        ],
    }

    runs_dir = Path(__file__).parent.parent / "runs"
    runs_dir.mkdir(exist_ok=True)

    seed_file = runs_dir / "run_seed_example.json"
    if not seed_file.exists():
        with open(seed_file, "w") as f:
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
        autopilot = st.toggle(
            "🚁 Autopilot Mode",
            help="When enabled, the workflow runs automatically through all phases",
        )

        st.markdown("---")
        st.header("📊 Workflow Phases")
        st.markdown(
            """
        **Ideation (10%)** - Generate ideas and concepts
        
        **Planning (40%)** - Create detailed strategies
        
        **Execution (40%)** - Build and implement
        
        **Review (10%)** - Validate and finalize
        """
        )

        st.markdown("---")
        st.header("🤖 Available Agents")
        st.markdown(
            """
        - **Ideation Agent** - Brainstorming & concept generation
        - **Planning Agent** - Strategic planning & architecture
        - **Execution Agent** - Implementation & development
        - **Review Agent** - Quality assurance & validation
        """
        )

    # Main content tabs
    tab1, tab2, tab3, tab4 = st.tabs(["🚀 New Workflow", "📁 Saved Runs", "📋 About", "📈 Simulation"])

    with tab1:
        st.header("🚀 Start New Workflow")

        # Task input
        task_description = st.text_area(
            "📝 Describe your task or project:",
            placeholder="e.g., Build a customer analytics dashboard, Create a mobile app for food delivery, Design a machine learning pipeline...",
            height=100,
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
                    with open(filepath, "r") as f:
                        st.download_button(
                            label="📥 Download Results",
                            data=f.read(),
                            file_name=Path(filepath).name,
                            mime="application/json",
                        )

    with tab2:
        st.header("📁 Saved Workflow Runs")

        runs = load_workflow_runs()

        if not runs:
            st.info("No saved runs found. Complete a workflow to see results here.")
        else:
            for i, run in enumerate(runs):
                with st.expander(
                    f"📋 {run.get('task_description', 'Unknown Task')} - {run.get('timestamp', 'Unknown Time')[:10]}"
                ):
                    col1, col2, col3 = st.columns(3)

                    with col1:
                        st.metric("Status", run.get("status", "unknown").title())
                    with col2:
                        st.metric("Duration", f"{run.get('total_duration', 0):.1f}s")
                    with col3:
                        st.metric("Autopilot", "Yes" if run.get("autopilot_mode") else "No")

                    st.markdown("**Steps Completed:**")
                    for step in run.get("steps", []):
                        st.markdown(
                            f"- ✅ {step['name']} ({step['percentage']}%) - {step['agent']}"
                        )

                    # Download button for individual run
                    run_json = json.dumps(run, indent=2, default=str)
                    st.download_button(
                        label="📥 Download Run",
                        data=run_json,
                        file_name=f"run_{run.get('workflow_id', 'unknown')}.json",
                        mime="application/json",
                        key=f"download_{i}",
                    )

    with tab3:
        st.header("📋 About AiCan 2.0 Demo")

        st.markdown(
            """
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
        """
        )

        st.markdown("---")
        st.markdown("*Built with ❤️ using AiCan 2.0 and Streamlit*")

    with tab4:
        st.header("📈 Phase 3 Suite 3 (Penetration) Simulation")

        if st.button("▶️ Run Simulation"):
            with st.spinner("Running simulation..."):
                results = run_phase3_suite3_simulation()
                st.success("Simulation complete!")

                st.json(results)

                # Provide a download button for the results
                with open("phase3-results-suite3.json", "r") as f:
                    st.download_button(
                        label="📥 Download Results",
                        data=f.read(),
                        file_name="phase3-results-suite3.json",
                        mime="application/json",
                    )


if __name__ == "__main__":
    main()
