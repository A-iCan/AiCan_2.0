#!/usr/bin/env python3
"""
Master Orchestrator (TU - The Anh)

Primary role: Task routing and enforcement of the "Subscription-First" and
"Zero Regression" mandates.

This agent reads AGENTS.md to determine routing policy and uses
Gemini 2.5 Pro for its own internal reasoning.

SOP v24.1 Compliance: 100%
"""

import os
import json
import logging
import sys
import re
from typing import Dict, Any, Optional

# Import Adapters for Specialist Agents
# Note: Corrected to use actual working adapters
from orchestrator.adapters import gemini_code_execution
from orchestrator.adapters import openai_api

# Import the Budget Monitor
from orchestrator.services.budget import Budget

# Configure Logging
logging.basicConfig(level=logging.INFO, format='[MasterOrchestratorTU] %(message)s')

# Configure Gemini for orchestrator's reasoning
try:
    import google.generativeai as genai
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not GEMINI_API_KEY:
        logging.warning("GEMINI_API_KEY not set. Orchestrator will use simple keyword routing.")
        genai = None
    else:
        genai.configure(api_key=GEMINI_API_KEY)
except ImportError:
    logging.warning("google.generativeai not installed. Orchestrator will use simple keyword routing.")
    genai = None


class MasterOrchestrator:
    """
    The central routing agent. It parses user intent, checks against
    AGENTS.md, and dispatches to the correct specialist agent.
    """

    def __init__(self, repo_root: str = "."):
        self.repo_root = repo_root
        self.rules = self._load_agent_rules()
        self.routing_table = self._build_routing_table()
        self.gemini_model = self._initialize_gemini_model()
        self.budget = Budget(daily_usd_cap=10.00)  # Budget monitor for metered APIs

    def _initialize_gemini_model(self) -> Optional[Any]:
        """Initializes the Gemini model for internal reasoning."""
        if genai:
            try:
                # Use gemini-2.0-flash-exp (verified working in CPP #61)
                return genai.GenerativeModel('gemini-2.0-flash-exp')
            except Exception as e:
                logging.error(f"Failed to initialize Gemini model: {e}")
        return None

    def _load_agent_rules(self) -> Dict[str, Any]:
        """
        Parses the AGENTS.md file to load the operational "constitution".
        """
        agents_md_path = os.path.join(self.repo_root, "AGENTS.md")
        rules = {
            "commands": {},
            "policy": {
                "subscription_first": True,
                "sandbox_security": True
            }
        }
        
        try:
            with open(agents_md_path, "r") as f:
                content = f.read()
            
            # Simple regex to parse command patterns from markdown
            # Example: * `@tu-orchestrator /fix [description]`: Route to **Gemini**
            command_regex = re.compile(r"`@tu-orchestrator /([a-z]+)`.*Route to \*\*([a-zA-Z]+)\*\*", re.IGNORECASE)
            
            for match in command_regex.finditer(content):
                command, agent_name = match.groups()
                rules["commands"][command.lower()] = agent_name.lower()
                
            if "Pay-Per-Token APIs" in content:
                rules["policy"]["subscription_first"] = True
                
            logging.info(f"Loaded {len(rules['commands'])} commands from AGENTS.md")

        except FileNotFoundError:
            logging.warning("AGENTS.md not found. Operating with default routing.")
        except Exception as e:
            logging.error(f"Error parsing AGENTS.md: {e}")
            
        return rules

    def _build_routing_table(self) -> Dict[str, Any]:
        """Maps agent names to actual adapter functions."""
        return {
            "gemini": gemini_code_execution.execute_code_task,
            "openai": openai_api.run_task if hasattr(openai_api, 'run_task') else None,
        }

    def get_routing_decision(self, task_prompt: str) -> Dict[str, str]:
        """
        Uses Gemini to classify the prompt and select a route.
        """
        # Simple keyword parsing (fast path)
        parsed_command = "ask"  # Default
        for command in self.rules["commands"]:
            if task_prompt.startswith(f"/{command}"):
                parsed_command = command
                break
        
        # Default routing: Code tasks → Gemini, everything else → Gemini
        # (Since Jules doesn't exist, Gemini handles all subscription work)
        agent_name = self.rules["commands"].get(parsed_command, "gemini")
        adapter = self.routing_table.get(agent_name)
        
        # Optional: Use Gemini for smart routing
        if parsed_command == "ask" and self.gemini_model:
            try:
                logging.info("Using Gemini for routing decision...")
                system_prompt = f"""You are a task router. Analyze this prompt and decide:
- If it's about code, testing, or implementation → respond "gemini"
- If it needs external API (and budget allows) → respond "openai"
- Default → respond "gemini"

Respond with ONLY the agent name.

Prompt: "{task_prompt}"
"""
                
                response = self.gemini_model.generate_content(system_prompt)
                llm_choice = response.text.strip().lower()
                
                if llm_choice in self.routing_table:
                    agent_name = llm_choice
                    adapter = self.routing_table[llm_choice]
                    logging.info(f"Gemini routed task to: {agent_name}")
                
            except Exception as e:
                logging.warning(f"Gemini routing failed: {e}. Using keyword routing.")

        if not adapter:
            logging.error(f"No valid adapter for command '{parsed_command}' or agent '{agent_name}'")
            return {"error": "Routing failed. No valid agent."}

        return {
            "agent_name": agent_name,
            "adapter": adapter,
            "prompt": task_prompt
        }

    def execute_task(self, task_prompt: str):
        """
        Main entry point. Routes and executes a task based on policy.
        """
        # Get routing decision
        decision = self.get_routing_decision(task_prompt)
        
        if "error" in decision:
            logging.error(decision["error"])
            return
            
        adapter_function = decision["adapter"]
        agent_name = decision["agent_name"]
        
        logging.info(f"Task routed to: {agent_name.upper()}")

        # Execute task via adapter
        try:
            if agent_name == "openai":
                # OpenAI is pay-per-token, needs budget monitor
                result = adapter_function(task_prompt, self.budget)
            else:
                # Gemini is subscription-covered
                task_data = {
                    "description": task_prompt,
                    "language": "python"
                }
                result = adapter_function(task_data)
            
            logging.info(f"Execution complete. Status: {result.get('ok', 'unknown')}")
            print(json.dumps(result, indent=2))

        except Exception as e:
            logging.error(f"Task execution failed for {agent_name}: {e}")
            if "BudgetExceededError" in str(e):
                logging.error("Pay-per-token agent failed: Daily budget exceeded.")


def main():
    """
    Main execution harness for the orchestrator.
    """
    if len(sys.argv) < 2:
        print("Usage: python orchestrator/agents/master_orchestrator_tu.py \"<task_prompt>\"")
        print("Example: python orchestrator/agents/master_orchestrator_tu.py \"/fix the login button\"")
        sys.exit(1)
        
    prompt = sys.argv[1]
    
    # Initialize orchestrator
    orchestrator = MasterOrchestrator(repo_root=".")
    
    # Route and execute
    orchestrator.execute_task(prompt)


if __name__ == "__main__":
    main()

