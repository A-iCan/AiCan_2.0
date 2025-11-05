import os
import subprocess
import json
from orchestrator.services.quota_store import DistributedQuotaStore
from orchestrator.services.github_client import GitHubAppClient

# --- METERED API ADAPTERS (Costly) ---

def _call_openai_api(prompt: str, local_rag_context: str) -> str:
    """
    Calls the METERED OpenAI API.
    This call MUST be gated by a budget manager and Local RAG.
    """
    # This is where you would import openai and make the call,
    # after the BudgetGuard and LocalRAGService have approved.
    print(f"--- METERED CALL (OpenAI) ---")
    print(f"Context size: {len(local_rag_context)} chars")
    print(f"Prompt: {prompt}")
    # response = openai.ChatCompletion.create(...)
    return f"Mocked OpenAI response for: {prompt}"

def _call_google_metered_api(prompt: str) -> str:
    """
    Calls the METERED Google API.
    This is the "Billing Trap" and should be AVOIDED.
    """
    # This is what we OMIT.
    # import google.generativeai as genai
    # model = genai.GenerativeModel(...)
    # response = model.generate_content(prompt)
    print(f"--- METERED CALL (Google) ---")
    return "Mocked Google API response."


# --- SUBSCRIPTION TOOL ADAPTERS (Free / Included) ---

def _call_google_jules_cli(task_prompt: str) -> dict:
    """
    Calls the SUBSCRIPTION-COVERED Google Jules CLI.
    This consumes one of the 300 daily tasks.
    """
    print("--- SUBSCRIPTION CALL (Google Jules CLI) ---")
    # This is a mock. A real implementation would need to handle
    # the `jules` command, credentials, and async polling.
    try:
        # Example: jules remote new --repo ... --spec "..."
        # We simulate a successful dispatch.
        result = subprocess.run(
            ["jules", "remote", "new", "--spec", task_prompt, "--mock-run"], 
            capture_output=True, text=True, check=True
        )
        return {"status": "dispatched", "output": result.stdout}
    except Exception as e:
        print(f"Jules CLI call failed: {e}")
        return {"status": "error", "output": str(e)}

def _call_google_gemini_cli(prompt: str) -> dict:
    """
    Calls the SUBSCRIPTION-COVERED Google Gemini CLI.
    This uses the "higher daily request limits".
    """
    print("--- SUBSCRIPTION CALL (Google Gemini CLI) ---")
    try:
        # Example: gemini prompt "..."
        result = subprocess.run(
            ["gemini", "prompt", prompt], 
            capture_output=True, text=True, check=True
        )
        return {"status": "success", "output": result.stdout}
    except Exception as e:
        print(f"Gemini CLI call failed: {e}")
        return {"status": "error", "output": str(e)}


# --- THE MAIN ROUTER ---

class TaskRouter:
    
    def __init__(self, installation_id: int, owner: str, repo: str):
        self.app_client = GitHubAppClient(installation_id)
        self.quota_store = DistributedQuotaStore(self.app_client, owner, repo)
        self.owner = owner
        self.repo = repo
        # TODO: Initialize your LocalRAGService
        # self.rag_service = LocalRAGService()

    def execute_autonomous_task(self, task_prompt: str, task_type: str):
        """
        Routes a task according to the "Subscription-First" mandate
        and "Ephemeral Sandbox" security model.
        """
        
        # 1. Read the AGENTS.md file for rules
        # (Implementation of _get_file from quota_store)
        # rules = self.quota_store._get_file("AGENTS.md").get("content", {})
        # mandate = rules.get("economic_policy", {})
        
        commands_to_run = ""
        description = ""

        # --- "Subscription-First" Routing Logic ---
        
        if task_type == "coding":
            # Policy: Use Google Jules first.
            if self.quota_store.check_and_increment("jules_daily_tasks", 300):
                # We have a Jules quota!
                description = f"Autonomous coding task (Jules): {task_prompt}"
                # The command dispatches to the Jules CLI tool
                # This assumes the 'jules' CLI is installed in the sandbox
                commands_to_run = f'echo "Dispatching to Google Jules (Subscription)..." \n' \
                                  f'jules remote new --spec "{task_prompt}" --repo "https://github.com/{self.owner}/{self.repo}.git"'
            else:
                # No Jules quota. Fallback to metered OpenAI.
                description = f"Autonomous coding task (OpenAI Fallback): {task_prompt}"
                
                # --- COST CONTROL (Neural Network Pruning) ---
                # 1. Get Local RAG context
                # context = self.rag_service.get_context_for_prompt(task_prompt)
                
                # 2. Check Budget
                # if not self.budget_guard.check_spend("openai", 0.50):
                #    return "Error: OpenAI budget exceeded."

                # This would call your local_rag_service and budget_guard
                # For now, we simulate the call.
                commands_to_run = f'echo "Jules quota full. Falling back to metered OpenAI." \n' \
                                  f'# This would call the local_rag_service and openai API \n' \
                                  f'echo "Simulating OpenAI call for: {task_prompt}"'
        
        elif task_type == "research":
            # Policy: Use Google Gemini CLI first.
            if self.quota_store.check_and_increment("gemini_cli_daily", 5000):
                description = f"Autonomous research task (Gemini CLI): {task_prompt}"
                commands_to_run = f'echo "Dispatching to Google Gemini CLI (Subscription)..." \n' \
                                  f'gemini prompt "{task_prompt}"'
            else:
                # Fallback to metered OpenAI
                description = f"Autonomous research task (OpenAI Fallback): {task_prompt}"
                commands_to_run = f'echo "Gemini CLI quota full. Falling back to metered OpenAI." \n' \
                                  f'echo "Simulating OpenAI call for: {task_prompt}"'

        else:
            description = f"Unknown task type: {task_prompt}"
            commands_to_run = f'echo "Error: Unknown task type." \n exit 1'


        # --- "Ephemeral Sandbox" Dispatch ---
        # All paths lead to dispatching to the secure GitHub Actions runner.
        # No code is executed locally.
        self.app_client.dispatch_workflow(
            owner=self.owner,
            repo=self.repo,
            issue_number=123, # TODO: Get this from the webhook payload
            commands=commands_to_run,
            description=description
        )

