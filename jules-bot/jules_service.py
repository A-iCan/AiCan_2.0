"""
Jules Bot - GitHub Automation Service (GCloud-Native)
Webhook-driven PR creation and auto-merge without GitHub Actions
Runs on Google Cloud Run with Cloud Build integration
"""

import os
import json
import logging
import asyncio
from datetime import datetime
from typing import Dict, List, Optional
from fastapi import FastAPI, BackgroundTasks, HTTPException, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel
from github import Github, GithubException
from anthropic import Anthropic
from google.cloud import secretmanager
import schedule
import time
import threading

from webhook_validator import WebhookValidator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="Jules Bot", version="1.0.0")

# Configuration
PROJECT_ID = os.getenv("GCP_PROJECT_ID", "gen-lang-client-0749691400")
REPO_NAME = "A-iCan/AiCan_2.0"
JULES_LABEL = "jules"
TEAM_BUS_ISSUE = 525
AUTO_MERGE_ENABLED = os.getenv("AUTO_MERGE_ENABLED", "true").lower() == "true"
AUTO_MERGE_TIMEOUT = int(os.getenv("AUTO_MERGE_TIMEOUT", "900"))  # 15 minutes
CI_POLL_INTERVAL = int(os.getenv("CI_POLL_INTERVAL", "30"))  # 30 seconds
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")  # Loaded from Secret Manager

class JulesConfig(BaseModel):
    sourceContext: Dict
    automationMode: str = "AUTO_CREATE_PR"

class JulesTask(BaseModel):
    issue_number: int
    title: str
    body: str
    labels: List[str]
    config: Optional[JulesConfig] = None

class JulesBot:
    """Main Jules Bot class"""

    def __init__(self):
        self.github_token = self._get_secret("GH_TOKEN")
        self.anthropic_key = self._get_secret("anthropic-api-key")
        webhook_secret = self._get_secret("github-webhook-secret")
        self.webhook_validator = WebhookValidator(webhook_secret)
        self.gh = Github(self.github_token)
        self.claude = Anthropic(api_key=self.anthropic_key)
        self.repo = self.gh.get_repo(REPO_NAME)
        logger.info(f"Jules Bot initialized for repo: {REPO_NAME}")
        logger.info(f"Webhook validation: enabled, Auto-merge: {AUTO_MERGE_ENABLED}")

    def _get_secret(self, secret_name: str) -> str:
        """Retrieve secret from GCP Secret Manager"""
        try:
            client = secretmanager.SecretManagerServiceClient()
            name = f"projects/{PROJECT_ID}/secrets/{secret_name}/versions/latest"
            response = client.access_secret_version(request={"name": name})
            return response.payload.data.decode("UTF-8")
        except Exception as e:
            logger.error(f"Failed to get secret {secret_name}: {e}")
            raise

    def parse_jules_config(self, issue_body: str) -> Optional[JulesConfig]:
        """Extract Jules configuration from issue body"""
        try:
            # Find JSON config block in issue body
            if "```json" in issue_body:
                start = issue_body.index("```json") + 7
                end = issue_body.index("```", start)
                config_str = issue_body[start:end].strip()
                config_data = json.loads(config_str)
                return JulesConfig(**config_data)
        except Exception as e:
            logger.warning(f"Failed to parse Jules config: {e}")
        return None

    def generate_code_with_claude(self, task: JulesTask) -> str:
        """Use Claude to generate code for the task"""
        prompt = f"""You are Jules, an autonomous coding agent. Generate production-ready code for this task:

Title: {task.title}
Description:
{task.body}

Requirements:
1. Generate complete, working code
2. Include proper error handling
3. Add comprehensive comments
4. Follow project coding standards
5. Write tests if applicable

Return only the code implementation, no explanations."""

        try:
            message = self.claude.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=4096,
                messages=[{"role": "user", "content": prompt}]
            )
            return message.content[0].text
        except Exception as e:
            logger.error(f"Claude API error: {e}")
            raise

    def create_branch(self, issue_number: int, base_branch: str = "main") -> str:
        """Create a new branch for the PR"""
        branch_name = f"jules/issue-{issue_number}-{int(time.time())}"
        base_ref = self.repo.get_git_ref(f"heads/{base_branch}")
        self.repo.create_git_ref(f"refs/heads/{branch_name}", base_ref.object.sha)
        logger.info(f"Created branch: {branch_name}")
        return branch_name

    def create_or_update_file(self, branch: str, file_path: str, content: str, message: str):
        """Create or update a file in the repository"""
        try:
            # Try to get existing file
            file = self.repo.get_contents(file_path, ref=branch)
            self.repo.update_file(
                file_path,
                message,
                content,
                file.sha,
                branch=branch
            )
            logger.info(f"Updated file: {file_path}")
        except GithubException as e:
            if e.status == 404:
                # File doesn't exist, create it
                self.repo.create_file(
                    file_path,
                    message,
                    content,
                    branch=branch
                )
                logger.info(f"Created file: {file_path}")
            else:
                raise

    def create_pull_request(self, task: JulesTask, branch: str, base_branch: str = "main") -> int:
        """Create a pull request for the task"""
        pr_title = f"[Jules] {task.title}"
        pr_body = f"""## Automated PR by Jules Bot

### Original Issue
Resolves #{task.issue_number}

### Task Description
{task.body[:500]}...

### Implementation
This PR was automatically generated by Jules Bot using Claude AI.

### Configuration
```json
{{
  "automationMode": "AUTO_CREATE_PR",
  "source": "jules-bot-cloud-run"
}}
```

### Testing
- [ ] Code compiles/runs
- [ ] Tests pass
- [ ] No regressions

---
🤖 Generated with Jules Bot on Cloud Run
"""

        pr = self.repo.create_pull(
            title=pr_title,
            body=pr_body,
            head=branch,
            base=base_branch
        )
        logger.info(f"Created PR #{pr.number}: {pr_title}")
        return pr.number

    def auto_merge_pr(self, pr_number: int) -> bool:
        """
        Auto-merge PR if all checks pass (GCloud-Native Implementation)
        Replaces GitHub Actions workflow

        Args:
            pr_number: PR number to merge

        Returns:
            True if merged successfully, False otherwise
        """
        try:
            if not AUTO_MERGE_ENABLED:
                logger.info("Auto-merge is disabled via configuration")
                return False

            pr = self.repo.get_pull(pr_number)
            logger.info(f"Starting auto-merge process for PR #{pr_number}")

            # Wait for CI checks to start (max 60 seconds)
            logger.info("Waiting for CI checks to initialize...")
            time.sleep(30)

            # Poll for check completion
            start_time = time.time()
            max_wait = AUTO_MERGE_TIMEOUT

            while time.time() - start_time < max_wait:
                # Refresh PR data
                pr = self.repo.get_pull(pr_number)

                # Check if PR is still open
                if pr.state != "open":
                    logger.warning(f"PR #{pr_number} is no longer open (state: {pr.state})")
                    return False

                # Check mergeability
                if pr.mergeable is False:
                    logger.warning(f"PR #{pr_number} has merge conflicts")
                    pr.create_issue_comment(
                        "⚠️ **Auto-merge blocked:** This PR has merge conflicts. "
                        "Please resolve conflicts manually."
                    )
                    return False

                # Get commit status
                commit = pr.get_commits().reversed[0]  # Latest commit
                combined_status = commit.get_combined_status()

                logger.info(
                    f"PR #{pr_number} check status: {combined_status.state} "
                    f"({combined_status.total_count} checks)"
                )

                # Check if all checks passed
                if combined_status.state == "success":
                    logger.info(f"✅ All checks passed for PR #{pr_number}")

                    # Final pre-merge validation
                    if pr.mergeable:
                        try:
                            # Merge using squash method
                            merge_result = pr.merge(
                                commit_title=f"Auto-merge: {pr.title}",
                                commit_message=f"Merged by Jules Bot (GCloud)\n\nResolves #{pr_number}",
                                merge_method="squash"
                            )

                            if merge_result.merged:
                                logger.info(f"✅ Successfully merged PR #{pr_number}")
                                elapsed = time.time() - start_time
                                self.post_to_team_bus(
                                    f"✅ **Jules Bot Auto-Merged PR #{pr_number}**\n\n"
                                    f"**Title:** {pr.title}\n"
                                    f"**Time to merge:** {elapsed:.1f}s\n"
                                    f"**Checks:** {combined_status.total_count} passed\n"
                                    f"**URL:** {pr.html_url}"
                                )
                                return True
                            else:
                                logger.error(f"Merge API returned merged=False for PR #{pr_number}")
                                return False

                        except GithubException as e:
                            logger.error(f"GitHub API error during merge: {e}")
                            pr.create_issue_comment(
                                f"❌ **Auto-merge failed:** {e.data.get('message', str(e))}"
                            )
                            return False
                    else:
                        logger.warning("PR mergeable status changed to False, retrying...")
                        time.sleep(CI_POLL_INTERVAL)
                        continue

                elif combined_status.state == "failure":
                    logger.warning(f"❌ Checks failed for PR #{pr_number}")
                    failed_checks = [
                        status for status in commit.get_statuses()
                        if status.state == "failure"
                    ]
                    failure_summary = "\n".join(
                        f"- {check.context}: {check.description}"
                        for check in failed_checks[:5]
                    )
                    pr.create_issue_comment(
                        f"❌ **Auto-merge blocked:** CI checks failed\n\n"
                        f"Failed checks:\n{failure_summary}\n\n"
                        f"Please fix the issues and push new commits."
                    )
                    return False

                elif combined_status.state == "pending":
                    elapsed = time.time() - start_time
                    logger.info(
                        f"Checks still pending for PR #{pr_number} "
                        f"(elapsed: {elapsed:.0f}s / {max_wait}s)"
                    )
                    time.sleep(CI_POLL_INTERVAL)
                    continue

                else:
                    logger.warning(f"Unknown check state: {combined_status.state}")
                    time.sleep(CI_POLL_INTERVAL)
                    continue

            # Timeout reached
            logger.warning(f"Auto-merge timeout ({max_wait}s) reached for PR #{pr_number}")
            pr.create_issue_comment(
                f"⏱️ **Auto-merge timeout:** CI checks did not complete within {max_wait}s. "
                f"Please merge manually after checks pass."
            )
            return False

        except Exception as e:
            logger.error(f"Failed to auto-merge PR #{pr_number}: {e}", exc_info=True)
            try:
                pr.create_issue_comment(
                    f"❌ **Auto-merge error:** {str(e)}\n\n"
                    f"Please merge manually or contact the development team."
                )
            except:
                pass
            return False

    def post_to_team_bus(self, message: str):
        """Post update to Team Bus (Issue #525)"""
        try:
            issue = self.repo.get_issue(TEAM_BUS_ISSUE)
            timestamp = datetime.utcnow().isoformat() + "Z"
            comment = f"""## 🤖 Jules Bot Update

**Timestamp:** {timestamp}
**From:** Jules Bot (Cloud Run)

{message}

---
```json
{{
  "type": "JULES_STATUS",
  "timestamp": "{timestamp}",
  "source": "cloud-run",
  "priority": "P1"
}}
```
"""
            issue.create_comment(comment)
            logger.info(f"Posted to Team Bus: {message}")
        except Exception as e:
            logger.error(f"Failed to post to Team Bus: {e}")

    def process_jules_task(self, task: JulesTask) -> Dict:
        """Process a single Jules task"""
        try:
            logger.info(f"Processing task: Issue #{task.issue_number}")

            # Parse configuration
            config = task.config or self.parse_jules_config(task.body)
            if not config:
                return {"status": "error", "message": "No Jules configuration found"}

            # Get base branch from config
            base_branch = config.sourceContext.get("githubRepoContext", {}).get("startingBranch", "main")

            # Generate code with Claude
            logger.info("Generating code with Claude...")
            generated_code = self.generate_code_with_claude(task)

            # Create branch
            branch = self.create_branch(task.issue_number, base_branch)

            # Determine file path from task
            # This is simplified - in production, parse from task description
            file_path = f"implementations/jules_task_{task.issue_number}.py"

            # Create/update file
            commit_message = f"feat: Implement {task.title}\n\nResolves #{task.issue_number}\nGenerated by Jules Bot"
            self.create_or_update_file(branch, file_path, generated_code, commit_message)

            # Create PR
            pr_number = self.create_pull_request(task, branch, base_branch)

            # Auto-merge if configured
            if config.automationMode == "AUTO_CREATE_PR":
                # Wait a bit for CI to start
                time.sleep(10)
                self.auto_merge_pr(pr_number)

            result = {
                "status": "success",
                "issue": task.issue_number,
                "branch": branch,
                "pr": pr_number
            }

            logger.info(f"Task completed: {result}")
            return result

        except Exception as e:
            logger.error(f"Task processing failed: {e}")
            return {"status": "error", "message": str(e)}

    def scan_for_tasks(self) -> List[JulesTask]:
        """Scan repository for new Jules tasks"""
        tasks = []
        try:
            issues = self.repo.get_issues(state="open", labels=[JULES_LABEL])
            for issue in issues:
                # Check if already processed (has PR)
                if issue.pull_request:
                    continue

                task = JulesTask(
                    issue_number=issue.number,
                    title=issue.title,
                    body=issue.body or "",
                    labels=[l.name for l in issue.labels]
                )
                tasks.append(task)

            logger.info(f"Found {len(tasks)} pending Jules tasks")
        except Exception as e:
            logger.error(f"Failed to scan for tasks: {e}")

        return tasks

    def run_automation_cycle(self):
        """Run one automation cycle"""
        logger.info("Starting automation cycle...")
        tasks = self.scan_for_tasks()

        results = []
        for task in tasks:
            result = self.process_jules_task(task)
            results.append(result)
            time.sleep(5)  # Rate limiting

        if results:
            summary = f"Processed {len(results)} tasks: {sum(1 for r in results if r['status'] == 'success')} succeeded, {sum(1 for r in results if r['status'] == 'error')} failed"
            self.post_to_team_bus(summary)

        logger.info("Automation cycle complete")
        return results

# Global Jules Bot instance
jules_bot = None

def init_jules_bot():
    """Initialize Jules Bot (called on startup)"""
    global jules_bot
    try:
        jules_bot = JulesBot()
        logger.info("Jules Bot initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize Jules Bot: {e}")
        raise

# Background scheduler
def run_scheduler():
    """Run the scheduler in background thread"""
    schedule.every(15).minutes.do(lambda: jules_bot.run_automation_cycle() if jules_bot else None)
    while True:
        schedule.run_pending()
        time.sleep(60)

# FastAPI endpoints
@app.on_event("startup")
async def startup_event():
    """Initialize on startup"""
    init_jules_bot()
    # Start scheduler in background thread
    scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()
    logger.info("Scheduler started")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return JSONResponse({
        "status": "healthy",
        "service": "jules-bot",
        "version": "2.0-gcloud-native",
        "auto_merge_enabled": AUTO_MERGE_ENABLED,
        "timestamp": datetime.utcnow().isoformat()
    })

@app.post("/webhook/github")
async def github_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    GitHub Webhook Receiver (GCloud-Native Implementation)
    Handles: issues.labeled, pull_request events
    Replaces GitHub Actions triggers
    """
    if not jules_bot:
        raise HTTPException(status_code=503, detail="Jules Bot not initialized")

    try:
        # Get request data
        body = await request.body()
        headers = dict(request.headers)

        # Validate webhook signature
        is_valid, message = jules_bot.webhook_validator.validate_request(body, headers)
        if not is_valid:
            logger.warning(f"Webhook validation failed: {message}")
            return JSONResponse(
                status_code=403,
                content={"error": "Forbidden", "message": message}
            )

        # Parse payload
        payload = json.loads(body.decode('utf-8'))
        event_type = headers.get('x-github-event', 'unknown')

        logger.info(f"📨 Received webhook: {event_type}")

        # Route to appropriate handler
        if event_type == "issues":
            action = payload.get("action")
            if action == "labeled":
                label_name = payload.get("label", {}).get("name")
                if label_name == JULES_LABEL:
                    # Process Jules issue
                    background_tasks.add_task(
                        process_webhook_issue,
                        payload
                    )
                    return JSONResponse({
                        "status": "accepted",
                        "message": f"Processing Jules issue #{payload['issue']['number']}"
                    })

        elif event_type == "pull_request":
            action = payload.get("action")
            pr_number = payload.get("pull_request", {}).get("number")

            # Handle PR opened or synchronized (new commits)
            if action in ["opened", "synchronize"]:
                # Check if this is a Jules PR
                labels = [l["name"] for l in payload.get("pull_request", {}).get("labels", [])]
                if "jules:auto" in labels or any(l.startswith("jules") for l in labels):
                    logger.info(f"Jules PR #{pr_number} {action}, triggering auto-merge check")
                    # Queue auto-merge in background
                    background_tasks.add_task(
                        trigger_auto_merge,
                        pr_number
                    )

            return JSONResponse({
                "status": "accepted",
                "message": f"Processed PR #{pr_number} action: {action}"
            })

        elif event_type == "check_suite":
            # Handle check suite completion
            conclusion = payload.get("check_suite", {}).get("conclusion")
            if conclusion == "success":
                # Get associated PRs
                prs = payload.get("check_suite", {}).get("pull_requests", [])
                for pr in prs:
                    pr_number = pr.get("number")
                    if pr_number:
                        background_tasks.add_task(
                            trigger_auto_merge,
                            pr_number
                        )

            return JSONResponse({
                "status": "accepted",
                "message": "Check suite processed"
            })

        elif event_type == "ping":
            logger.info("📍 Webhook ping received")
            return JSONResponse({
                "status": "ok",
                "message": "Webhook configured successfully"
            })

        else:
            logger.info(f"Unhandled webhook event: {event_type}")
            return JSONResponse({
                "status": "ignored",
                "message": f"Event type '{event_type}' not handled"
            })

    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON payload: {e}")
        return JSONResponse(
            status_code=400,
            content={"error": "Bad Request", "message": "Invalid JSON"}
        )
    except Exception as e:
        logger.error(f"Webhook processing error: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": "Internal Server Error", "message": str(e)}
        )

async def process_webhook_issue(payload: dict):
    """
    Process issue.labeled webhook event
    Creates PR for Jules tasks
    """
    try:
        issue_data = payload.get("issue", {})
        issue_number = issue_data.get("number")
        issue_title = issue_data.get("title", "")
        issue_body = issue_data.get("body", "")
        labels = [l["name"] for l in issue_data.get("labels", [])]

        logger.info(f"Processing Jules issue #{issue_number}: {issue_title}")

        task = JulesTask(
            issue_number=issue_number,
            title=issue_title,
            body=issue_body,
            labels=labels
        )

        result = jules_bot.process_jules_task(task)
        logger.info(f"Task processing result: {result}")

    except Exception as e:
        logger.error(f"Error processing webhook issue: {e}", exc_info=True)

async def trigger_auto_merge(pr_number: int):
    """
    Trigger auto-merge for a PR
    Runs in background task
    """
    try:
        logger.info(f"Triggering auto-merge for PR #{pr_number}")
        success = jules_bot.auto_merge_pr(pr_number)
        if success:
            logger.info(f"✅ Auto-merge completed for PR #{pr_number}")
        else:
            logger.warning(f"⚠️ Auto-merge not completed for PR #{pr_number}")
    except Exception as e:
        logger.error(f"Error in auto-merge trigger: {e}", exc_info=True)

@app.post("/trigger")
async def trigger_automation(background_tasks: BackgroundTasks):
    """Manually trigger automation cycle"""
    if not jules_bot:
        raise HTTPException(status_code=503, detail="Jules Bot not initialized")

    background_tasks.add_task(jules_bot.run_automation_cycle)
    return {"status": "triggered", "message": "Automation cycle started"}

@app.post("/process-issue/{issue_number}")
async def process_specific_issue(issue_number: int, background_tasks: BackgroundTasks):
    """Process a specific issue"""
    if not jules_bot:
        raise HTTPException(status_code=503, detail="Jules Bot not initialized")

    try:
        issue = jules_bot.repo.get_issue(issue_number)
        task = JulesTask(
            issue_number=issue.number,
            title=issue.title,
            body=issue.body or "",
            labels=[l.name for l in issue.labels]
        )

        result = jules_bot.process_jules_task(task)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/status")
async def get_status():
    """Get current status"""
    if not jules_bot:
        return {"status": "not_initialized"}

    try:
        tasks = jules_bot.scan_for_tasks()
        return {
            "status": "running",
            "pending_tasks": len(tasks),
            "repo": REPO_NAME,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8080)))
