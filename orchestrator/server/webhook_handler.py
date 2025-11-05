import os
import hmac
import hashlib
import json
from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
import uvicorn
from orchestrator.services.github_app_client import GitHubAppClient
from orchestrator.services.subscription_router import TaskRouter

# --- SECURITY ---
# Load secrets from environment
GITHUB_WEBHOOK_SECRET = os.getenv("GITHUB_WEBHOOK_SECRET", "").encode("utf-8")
GITHUB_APP_ID = os.getenv("GITHUB_APP_ID")
# CRITICAL: Load the private key from a FILE PATH, not an environment variable
GITHUB_APP_PRIVATE_KEY_PATH = os.getenv("GITHUB_APP_PRIVATE_KEY_PATH")

if not GITHUB_WEBHOOK_SECRET or not GITHUB_APP_ID or not GITHUB_APP_PRIVATE_KEY_PATH:
    print("FATAL: Missing GITHUB_WEBHOOK_SECRET, GITHUB_APP_ID, or GITHUB_APP_PRIVATE_KEY_PATH")
    exit(1)

app = FastAPI()

async def verify_signature(request: Request):
    """Verify the GitHub HMAC signature."""
    body = await request.body()
    signature_header = request.headers.get('X-Hub-Signature-256', '')
    if not signature_header.startswith('sha256='):
        raise HTTPException(status_code=403, detail="Invalid signature header")
    
    signature = signature_header.split('=')[1]
    expected_signature = hmac.new(GITHUB_WEBHOOK_SECRET, body, hashlib.sha256).hexdigest()
    
    if not hmac.compare_digest(signature, expected_signature):
        raise HTTPException(status_code=403, detail="Invalid signature")
    return body

async def process_webhook_task(payload: dict):
    """
    Asynchronous task processing.
    This is where the 80% Artificial Intelligence Grind happens.
    """
    print(f"Processing task for issue #{payload.get('issue', {}).get('number')}")
    
    # Extract key information
    installation_id = payload.get("installation", {}).get("id")
    repo_owner = payload.get("repository", {}).get("owner", {}).get("login")
    repo_name = payload.get("repository", {}).get("name")
    issue_number = payload.get("issue", {}).get("number")
    task_prompt = payload.get("comment", {}).get("body", "")
    
    if not all([installation_id, repo_owner, repo_name, issue_number, task_prompt]):
        print("Incomplete payload, skipping.")
        return

    # 1. Initialize the correct, distributed-safe router
    router = TaskRouter(
        installation_id=installation_id,
        owner=repo_owner,
        repo=repo_name
    )
    
    # 2. Route the task
    # This will check quotas and dispatch to the correct tool (Jules, Gemini, or API)
    # The router itself handles dispatching to the ephemeral sandbox.
    await router.route_and_dispatch_task(
        task_prompt=task_prompt,
        issue_number=issue_number
    )

@app.post("/webhook")
async def github_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Main webhook endpoint. Receives, verifies, and queues tasks.
    This is the "Interface Trap" solution.
    """
    body = await verify_signature(request)
    payload = json.loads(body)
    
    # We only care about new issue comments
    if request.headers.get("X-GitHub-Event") == "issue_comment" and payload.get("action") == "created":
        comment_body = payload.get("comment", {}).get("body", "")
        
        # Check if our agent was mentioned (e.g., @aican-orchestrator)
        # TODO: Make this mention configurable
        if "@aican-orchestrator" in comment_body.lower():
            # Acknowledge the request immediately
            # Add the task to the background for processing
            background_tasks.add_task(process_webhook_task, payload)
            
            # TODO: Post a quick "Acknowledged" comment back to the issue
            
            pass

    return {"status": "accepted"}, 202
