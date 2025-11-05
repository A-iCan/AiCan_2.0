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
    Asynchronous task processing with distributed quota checking.
    This is where the 80% Artificial Intelligence Grind happens.

    Implementation phases:
    1. Parse payload and validate
    2. Initialize GitHub App Client
    3. Create Distributed Quota Store
    4. Atomically check subscription quota
    5. Route task to subscription-first router if quota available
    6. Post quota-exceeded message if not available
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

    try:
        # 1. Initialize GitHub App Client
        github_client = GitHubAppClient(
            app_id=GITHUB_APP_ID,
            installation_id=installation_id,
            private_key_path=GITHUB_APP_PRIVATE_KEY_PATH,
            owner=repo_owner,
            repo=repo_name
        )

        # 2. Initialize Distributed Quota Store
        try:
            from orchestrator.services.distributed_quota_store import DistributedQuotaStore
            quota_store = DistributedQuotaStore(github_client=github_client)
        except ImportError:
            print("WARNING: DistributedQuotaStore not available, skipping quota check")
            quota_store = None

        # 3. Atomic Quota Check (if available)
        quota_available = True
        if quota_store:
            resource_name = "jules_tasks"
            limit = 300  # Jules daily limit
            quota_available = await quota_store.check_and_increment(resource_name, limit)

        if quota_available:
            # 4. Route the task
            print(f"Quota available. Routing task for issue #{issue_number}")
            router = TaskRouter(
                installation_id=installation_id,
                owner=repo_owner,
                repo=repo_name
            )

            await router.route_and_dispatch_task(
                task_prompt=task_prompt,
                issue_number=issue_number
            )
        else:
            # 5. Post quota-exceeded message
            print(f"Quota EXCEEDED for issue #{issue_number}")
            await github_client.post_comment(
                issue_number=issue_number,
                body="⚠️ Quota Exceeded: My daily subscription limit has been reached. This task will be deferred."
            )

    except Exception as e:
        print(f"ERROR processing task: {e}")
        import traceback
        traceback.print_exc()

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
