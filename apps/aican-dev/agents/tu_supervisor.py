#!/usr/bin/env python3
"""
Tu Supervisor - The Central Orchestrator
All external triggers (webhooks, CLI, Notion) route through Tu with approval gates

This fixes the "conductor left the pit" problem by ensuring Tu orchestrates everything.
"""
from __future__ import annotations
import os, sys, subprocess, json
from typing import List, Optional, Literal, Dict, Any
from dataclasses import dataclass
from datetime import datetime

# Simple state management (no LangGraph dependency required)
@dataclass
class TuState:
    goal: str
    trigger_source: str = "manual"  
    plan: List[str] = None
    current_step: int = 0
    logs: List[str] = None
    artifacts: Dict[str, Any] = None
    require_human_approval: bool = True
    status: Literal["planning","building","testing","securing","deploy_ready","deployed","failed"] = "planning"
    error: Optional[str] = None
    thread_id: str = ""
    
    def __post_init__(self):
        if self.plan is None:
            self.plan = []
        if self.logs is None:
            self.logs = []
        if self.artifacts is None:
            self.artifacts = {}
        if not self.thread_id:
            self.thread_id = f"tu-{abs(hash(self.goal))}"

class TuSupervisor:
    """Tu - The Central Orchestrator"""
    
    def __init__(self):
        self.state_file = "tu_supervisor_state.json"
        
    def log(self, state: TuState, message: str):
        """Add log entry with timestamp"""
        timestamp = datetime.now().isoformat()
        log_entry = f"[{timestamp}] {message}"
        state.logs.append(log_entry)
        print(f"[Tu] {message}")
    
    def save_state(self, state: TuState):
        """Save state for pause/resume functionality"""
        state_dict = {
            "goal": state.goal,
            "trigger_source": state.trigger_source,
            "plan": state.plan,
            "current_step": state.current_step,
            "logs": state.logs,
            "artifacts": state.artifacts,
            "require_human_approval": state.require_human_approval,
            "status": state.status,
            "error": state.error,
            "thread_id": state.thread_id
        }
        
        with open(f"{state.thread_id}_{self.state_file}", 'w') as f:
            json.dump(state_dict, f, indent=2)
    
    def load_state(self, thread_id: str) -> Optional[TuState]:
        """Load state for resume functionality"""
        try:
            with open(f"{thread_id}_{self.state_file}", 'r') as f:
                data = json.load(f)
            
            state = TuState(
                goal=data["goal"],
                trigger_source=data["trigger_source"],
                plan=data["plan"],
                current_step=data["current_step"],
                logs=data["logs"],
                artifacts=data["artifacts"],
                require_human_approval=data["require_human_approval"],
                status=data["status"],
                error=data["error"],
                thread_id=data["thread_id"]
            )
            return state
        except (FileNotFoundError, json.JSONDecodeError, KeyError):
            return None
    
    def plan_phase(self, state: TuState) -> TuState:
        """Tu creates the execution plan"""
        self.log(state, f"🎯 Planning: {state.goal}")
        self.log(state, f"📡 Triggered by: {state.trigger_source}")
        
        # Create comprehensive plan based on AiCan phases
        state.plan = [
            "Capture requirements and initial setup",
            "Enrich with content and assets", 
            "Research and validate technical approach",
            "Build implementation with comprehensive testing",
            "Security scan and validation",
            "Deploy to production with monitoring"
        ]
        
        state.status = "building"
        self.log(state, f"📋 Created {len(state.plan)}-step execution plan")
        return state
    
    def delegate_phase(self, state: TuState) -> TuState:
        """Tu delegates to AiCan specialized agents"""
        if state.current_step >= len(state.plan):
            state.status = "securing"
            return state
            
        phases = ["capture", "enrich", "research", "build", "test", "deploy"]
        phase = phases[min(state.current_step, len(phases) - 1)]
        
        self.log(state, f"🤝 Delegating to {phase} agent...")
        
        try:
            # Use the existing AiCan system with Auto-Responder
            project_name = state.goal.replace(" ", "").replace("[", "").replace("]", "")[:20]
            
            # Check if Auto-Responder is available
            approve_cmd = ""
            if os.path.exists("tools/commands/approve.sh") and os.access("tools/commands/approve.sh", os.X_OK):
                approve_cmd = "./dev approve "
                self.log(state, f"✅ Using Auto-Responder for interactive commands")
            
            # Execute the phase
            cmd = f"{approve_cmd}claude run {phase}"
            self.log(state, f"▶️  Executing: {cmd}")
            
            # Run the command
            result = subprocess.run(
                ["bash", "-c", cmd], 
                capture_output=True, 
                text=True, 
                timeout=300,  # 5 minute timeout per phase
                cwd=os.getcwd()
            )
            
            # Store results
            output_key = f"{phase}_output"
            state.artifacts[output_key] = {
                "returncode": result.returncode,
                "stdout": result.stdout[-2000:],  # Last 2KB
                "stderr": result.stderr[-1000:] if result.stderr else "",
                "command": cmd
            }
            
            if result.returncode == 0:
                self.log(state, f"✅ {phase} phase completed successfully")
                state.current_step += 1
            else:
                self.log(state, f"❌ {phase} phase failed (exit code: {result.returncode})")
                state.error = f"{phase} failed: {result.stderr[:500]}"
                state.status = "failed"
                return state
                
        except subprocess.TimeoutExpired:
            self.log(state, f"⏱️  {phase} phase timed out")
            state.error = f"{phase} phase timed out after 5 minutes"
            state.status = "failed"
            return state
        except Exception as e:
            self.log(state, f"💥 {phase} phase error: {str(e)}")
            state.error = str(e)
            state.status = "failed"
            return state
        
        # Move to security if all phases complete
        if state.current_step >= 4:  # capture, enrich, research, build
            state.status = "securing"
            
        return state
    
    def security_phase(self, state: TuState) -> TuState:
        """Security validation checkpoint"""
        self.log(state, "🔒 Running security validation...")
        
        # Basic security checks
        security_checks = []
        
        # Check for secrets in code
        try:
            result = subprocess.run(
                ["bash", "-c", "grep -r 'api_key\\|password\\|secret' . --exclude-dir=.git --exclude-dir=node_modules || true"],
                capture_output=True, text=True, timeout=30
            )
            if result.stdout.strip():
                security_checks.append("⚠️  Potential secrets found in code")
            else:
                security_checks.append("✅ No obvious secrets detected")
        except:
            security_checks.append("⚠️  Could not run secret scan")
        
        # Check dependencies (if package.json exists)
        if os.path.exists("package.json"):
            try:
                result = subprocess.run(
                    ["bash", "-c", "npm audit --audit-level=high 2>/dev/null || echo 'audit not available'"],
                    capture_output=True, text=True, timeout=60
                )
                if "0 vulnerabilities" in result.stdout:
                    security_checks.append("✅ No high-severity npm vulnerabilities")
                else:
                    security_checks.append("⚠️  NPM vulnerabilities detected")
            except:
                security_checks.append("⚠️  Could not run npm audit")
        
        state.artifacts["security_scan"] = security_checks
        for check in security_checks:
            self.log(state, check)
        
        state.status = "deploy_ready"
        self.log(state, "🔒 Security validation complete")
        return state
    
    def approval_gate(self, state: TuState) -> TuState:
        """Human-in-the-loop approval checkpoint"""
        if not state.require_human_approval:
            self.log(state, "🤖 Auto-approval enabled, proceeding to deploy")
            state.status = "approved"
            return state
        
        # Save state for resume capability
        self.save_state(state)
        
        self.log(state, "⏸️  PAUSING for human approval")
        self.log(state, f"📋 Summary:")
        self.log(state, f"   Goal: {state.goal}")
        self.log(state, f"   Steps completed: {state.current_step}/{len(state.plan)}")
        self.log(state, f"   Status: {state.status}")
        
        if state.artifacts.get("security_scan"):
            self.log(state, "🔒 Security scan results:")
            for check in state.artifacts["security_scan"]:
                self.log(state, f"   {check}")
        
        self.log(state, "")
        self.log(state, f"🔧 To approve: python3 apps/aican-dev/agents/tu_resume.py --thread {state.thread_id} --approve")
        self.log(state, f"🔧 To reject:  python3 apps/aican-dev/agents/tu_resume.py --thread {state.thread_id} --reject")
        
        # Return special status to indicate pause
        state.status = "awaiting_approval"
        return state
    
    def deploy_phase(self, state: TuState) -> TuState:
        """Final deployment execution"""
        self.log(state, "🚀 Starting deployment phase...")
        
        try:
            # Use existing deployment logic
            project_name = state.goal.replace(" ", "").replace("[", "").replace("]", "")[:20]
            
            # Check for Auto-Responder
            approve_cmd = ""
            if os.path.exists("tools/commands/approve.sh"):
                approve_cmd = "./dev approve "
            
            cmd = f"{approve_cmd}claude run deploy"
            self.log(state, f"▶️  Executing deployment: {cmd}")
            
            result = subprocess.run(
                ["bash", "-c", cmd], 
                capture_output=True, 
                text=True, 
                timeout=600,  # 10 minute timeout for deployment
                cwd=os.getcwd()
            )
            
            state.artifacts["deploy_output"] = {
                "returncode": result.returncode,
                "stdout": result.stdout[-2000:],
                "stderr": result.stderr[-1000:] if result.stderr else "",
                "command": cmd
            }
            
            if result.returncode == 0:
                state.status = "deployed"
                self.log(state, "🎉 Deployment completed successfully!")
                self.log(state, f"📊 Final status: {state.status}")
            else:
                state.status = "failed"
                state.error = f"Deployment failed: {result.stderr[:500]}"
                self.log(state, f"❌ Deployment failed: {state.error}")
                
        except subprocess.TimeoutExpired:
            state.error = "Deployment timed out after 10 minutes"
            state.status = "failed"
            self.log(state, "⏱️  Deployment timed out")
        except Exception as e:
            state.error = str(e)
            state.status = "failed"
            self.log(state, f"💥 Deployment error: {e}")
            
        return state
    
    def orchestrate(self, goal: str, trigger_source: str = "manual", auto_approve: bool = False) -> TuState:
        """Main orchestration method - Tu conducts the entire flow"""
        state = TuState(
            goal=goal,
            trigger_source=trigger_source,
            require_human_approval=not auto_approve
        )
        
        try:
            # Phase 1: Planning
            state = self.plan_phase(state)
            self.save_state(state)
            
            # Phase 2: Delegate to agents
            while state.status == "building" and state.current_step < 4:
                state = self.delegate_phase(state)
                self.save_state(state)
                if state.status == "failed":
                    return state
            
            # Phase 3: Security validation
            if state.status == "securing":
                state = self.security_phase(state)
                self.save_state(state)
            
            # Phase 4: Human approval gate
            if state.status == "deploy_ready":
                state = self.approval_gate(state)
                self.save_state(state)
                
                # If awaiting approval, return here (will resume later)
                if state.status == "awaiting_approval":
                    return state
            
            # Phase 5: Deployment (only if approved)
            if state.status == "approved" or not state.require_human_approval:
                state = self.deploy_phase(state)
                self.save_state(state)
            
            return state
            
        except KeyboardInterrupt:
            self.log(state, "🛑 Orchestration interrupted by user")
            state.status = "failed"
            state.error = "Interrupted by user"
            return state
        except Exception as e:
            self.log(state, f"💥 Unexpected error in orchestration: {e}")
            state.status = "failed" 
            state.error = str(e)
            return state
    
    def resume(self, thread_id: str, approved: bool = False) -> Optional[TuState]:
        """Resume a paused orchestration"""
        state = self.load_state(thread_id)
        if not state:
            print(f"❌ No state found for thread: {thread_id}")
            return None
        
        if state.status != "awaiting_approval":
            print(f"❌ Thread {thread_id} is not awaiting approval (status: {state.status})")
            return state
        
        if approved:
            self.log(state, "✅ Human approval granted, proceeding with deployment")
            state.status = "approved"
            state = self.deploy_phase(state)
        else:
            self.log(state, "❌ Human approval denied, stopping orchestration")
            state.status = "failed"
            state.error = "Deployment rejected by human approval"
        
        self.save_state(state)
        return state

def main():
    """CLI interface for Tu Supervisor"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Tu Supervisor - Central AiCan Orchestrator")
    parser.add_argument("--goal", required=True, help="Goal for Tu to orchestrate")
    parser.add_argument("--source", default="manual", help="Trigger source (webhook, cli, notion, etc)")
    parser.add_argument("--auto-approve", action="store_true", help="Skip human approval gate")
    
    args = parser.parse_args()
    
    supervisor = TuSupervisor()
    
    print("🤖 Tu Supervisor Starting...")
    print(f"🎯 Goal: {args.goal}")
    print(f"📡 Source: {args.source}")
    print(f"🔐 Auto-approve: {args.auto_approve}")
    print()
    
    state = supervisor.orchestrate(
        goal=args.goal,
        trigger_source=args.source,
        auto_approve=args.auto_approve
    )
    
    print()
    print("🏁 Tu Orchestration Complete")
    print(f"📊 Final Status: {state.status}")
    if state.error:
        print(f"❌ Error: {state.error}")
    
    if state.status == "awaiting_approval":
        print(f"⏸️  Paused for approval - Thread ID: {state.thread_id}")
        sys.exit(2)  # Special exit code for pause
    elif state.status == "failed":
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()