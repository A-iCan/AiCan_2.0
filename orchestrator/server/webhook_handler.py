import os
import hmac
import hashlib
import json
from fastapi import FastAPI, Request, HTTPException
import uvicorn
# Import your orchestrator logic
# from orchestrator.main_orchestrator import handle_github_task

# --- SECURITY ---
# Load the GitHub App Webhook Secret from an environment variable
GITHUB_WEBHOOK_SECRET = os.getenv("GITHUB_WEBHOOK_SECRET", "").encode("utf-8")
if not GITHUB_WEBHOOK_SECRET:
    print("FATAL: GITHUB_WEBHOOK_SECRET is not set. Exiting.")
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

@app.post("/webhook")
async def github_webhook(request: Request):
    """
    Main webhook endpoint for the GitHub Application.
    This is the entry point from "Agent HQ".
    """
    body = await verify_signature(request)
    payload = json.loads(body)
    
    # We only care about issue comments that are new
    if request.headers.get("X-GitHub-Event") == "issue_comment" and payload.get("action") == "created":
        comment_body = payload.get("comment", {}).get("body", "")
        
        # Check if our agent was mentioned
        # TODO: Make this mention configurable
        if "@tu-orchestrator" in comment_body.lower():
            
            # --- TASK DISPATCH ---
            # This is where you trigger your n8n or LangGraph workflow.
            # For simplicity, we'll log it. In production, this would be
            # an async call to your orchestrator's job queue.
            print(f"Received task from issue #{payload.get('issue', {}).get('number')}")
            print(f"Task: {comment_body}")
            
            # --- PSEUDO-CODE for triggering the orchestrator ---
            # task_details = {
            #     "issue_number": payload.get("issue", {}).get("number"),
            #     "task_string": comment_body,
            #     "repo_owner": payload.get("repository", {}).get("owner", {}).get("login"),
            #     "repo_name": payload.get("repository", {}).get("name"),
            #     "installation_id": payload.get("installation", {}).get("id")
            # }
            # handle_github_task(task_details) # This would be your LangGraph entry point
            
            pass

    return {"status": "accepted"}, 202

if __name__ == "__main__":
    print("Starting GitHub Application Webhook Server...")
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8080)))

