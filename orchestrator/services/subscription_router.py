import os
import subprocess
import json
import re
from orchestrator.services.github_app_client import GitHubAppClient
from orchestrator.services.distributed_quota_store import DistributedQuotaStore
from orchestrator.services.local_rag import LocalRAGService

# --- CONFIGURATION ---
JULES_DAILY_LIMIT = 300
GEMINI_CLI_DAILY_LIMIT = 5000 # Example
OPENAI_API_DAILY_BUDGET_USD = 10.00 # Example

class TaskRouter:
    
    def __init__(self, installation_id: int, owner: str, repo: str):
        self.app_client = GitHubAppClient(installation_id)
        self.quota_store = DistributedQuotaStore(self.app_client, owner, repo)
        self.rag_service = LocalRAGService() # For OpenAI cost control
        self.owner = owner
        self.repo = repo

    def _classify_task(self, prompt: str) -> str:
        """Classifies task type based on prompt keywords."""
        prompt_lower = prompt.lower()
        if any(kw in prompt_lower for kw in ["fix", "refactor", "implement", "code", "test"]):
            return "coding"
        if any(kw in prompt_lower for kw in ["research", "analyze", "what is", "compare"]):
            return "research"
        return "general"

    def _sanitize_for_bash(self, text: str) -> str:
        """Escapes single quotes for safe bash execution."""
        return text.replace("'", "'\\''")

    async def route_and_dispatch_task(self, task_prompt: str, issue_number: int):
        """
        Routes a task according to the "Subscription-First" mandate
        and "Ephemeral Sandbox" security model.
        """
        
        # 1. Clean up prompt (remove mention)
        clean_prompt = re.sub(r"@aican-orchestrator", "", task_prompt, flags=re.IGNORECASE).strip()
        task_type = self._classify_task(clean_prompt)
        
        commands_to_run = ""
        description = ""

        # --- "Subscription-First" Routing Logic ---
        
        if task_type == "coding":
            # Policy: Use Google Jules first (Subscription-covered)
            if await self.quota_store.check_and_increment("jules_daily_tasks", JULES_DAILY_LIMIT):
                description = f"Autonomous coding task (Jules): {clean_prompt}"
                # The command dispatches to the Jules CLI tool
                # This assumes the 'jules' CLI is installed in the sandbox
                commands_to_run = f'echo "Dispatching to Google Jules (Subscription)..." \n' \
                                  f'jules remote new --spec \'{self._sanitize_for_bash(clean_prompt)}\' --repo "https://github.com/{self.owner}/{self.repo}.git"'
            else:
                # Fallback to metered OpenAI (gated by RAG and budget)
                description = f"Autonomous coding task (OpenAI Fallback): {clean_prompt}"
                
                # --- COST CONTROL (Neural Network Pruning) ---
                # 1. Get Local RAG context (cloned from Cursor)
                context = self.rag_service.get_context_for_prompt(clean_prompt)
                
                # 2. Check Budget (using quota store)
                if await self.quota_store.check_and_increment("openai_daily_budget_usd", OPENAI_API_DAILY_BUDGET_USD):
                    prompt_with_context = f"Context:\n{context}\n\nTask:\n{clean_prompt}"
                    commands_to_run = f'echo "Jules quota full. Falling back to metered OpenAI." \n' \
                                      f'# This would call the openai API via a secure script \n' \
                                      f'echo "Simulating OpenAI call for: {self._sanitize_for_bash(prompt_with_context)}"'
                else:
                    description = f"Task FAILED (OpenAI Budget Exceeded): {clean_prompt}"
                    commands_to_run = 'echo "Jules quota full AND OpenAI budget exceeded. Task failed." \n exit 1'
        
        elif task_type == "research":
            # Policy: Use Google Gemini CLI first (Subscription-covered)
            if await self.quota_store.check_and_increment("gemini_cli_daily", GEMINI_CLI_DAILY_LIMIT):
                description = f"Autonomous research task (Gemini CLI): {clean_prompt}"
                commands_to_run = f'echo "Dispatching to Google Gemini CLI (Subscription)..." \n' \
                                  f'gemini prompt \'{self._sanitize_for_bash(clean_prompt)}\''
            else:
                # Fallback to metered OpenAI
                description = f"Autonomous research task (OpenAI Fallback): {clean_prompt}"
                if await self.quota_store.check_and_increment("openai_daily_budget_usd", OPENAI_API_DAILY_BUDGET_USD):
                    commands_to_run = f'echo "Gemini CLI quota full. Falling back to metered OpenAI." \n' \
                                      f'echo "Simulating OpenAI call for: {self._sanitize_for_bash(clean_prompt)}"'
                else:
                    description = f"Task FAILED (OpenAI Budget Exceeded): {clean_prompt}"
                    commands_to_run = 'echo "Gemini CLI quota full AND OpenAI budget exceeded. Task failed." \n exit 1'

        else:
            description = f"General task (Gemini CLI): {clean_prompt}"
            commands_to_run = f'gemini prompt \'{self._sanitize_for_bash(clean_prompt)}\''


        # --- "Ephemeral Sandbox" Dispatch ---
        # All paths lead to dispatching to the secure GitHub Actions runner.
        await self.app_client.dispatch_workflow(
            owner=self.owner,
            repo=self.repo,
            issue_number=issue_number,
            commands=commands_to_run,
            description=description
        )

