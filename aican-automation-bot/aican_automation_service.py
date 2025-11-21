"""
AiCan Automation Bot - GitHub Automation Service (Claude AI-powered)

NOTE: This is NOT Google Jules - this is a custom Claude AI-powered automation bot.
For Google Jules integration, see: google-jules-orchestrator/

Monitors GitHub issues labeled 'aican-agent' and automatically creates/merges PRs.
Uses Claude Sonnet 4 for code generation.
Runs on Google Cloud Run.
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from github import Github, GithubException
from anthropic import Anthropic
from google.cloud import secretmanager
import schedule
import time
import threading

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="AiCan Automation Bot", version="1.0.0")

# Configuration
PROJECT_ID = os.getenv("GCP_PROJECT_ID", "gen-lang-client-0749691400")
REPO_NAME = "A-iCan/AiCan_2.0"
AUTOMATION_LABEL = "aican-agent"  # Primary label for this bot
TEAM_BUS_ISSUE = 525

class JulesConfig(BaseModel):
    sourceContext: Dict
    automationMode: str = "AUTO_CREATE_PR"

class JulesTask(BaseModel):
    issue_number: int
    title: str
    body: str
    labels: List[str]
    config: Optional[JulesConfig] = None

class AiCanAutomationBot:
    """Main AiCan Automation Bot class (Claude AI-powered)"""

    def __init__(self):
        self.github_token = self._get_secret("GH_TOKEN")
        self.anthropic_key = self._get_secret("anthropic-api-key")
        self.gh = Github(self.github_token)
        self.claude = Anthropic(api_key=self.anthropic_key)
        self.repo = self.gh.get_repo(REPO_NAME)
        logger.info(f"AiCan Automation Bot initialized for repo: {REPO_NAME}")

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
        prompt = f"""You are an AiCan automation agent. Generate production-ready code for this task:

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
        pr_title = f"[AiCan Bot] {task.title}"
        pr_body = f"""## Automated PR by AiCan Automation Bot

### Original Issue
Resolves #{task.issue_number}

### Task Description
{task.body[:500]}...

### Implementation
This PR was automatically generated by AiCan Automation Bot using Claude Sonnet 4.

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
🤖 Generated with AiCan Automation Bot on Cloud Run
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
        """Auto-merge PR if checks pass"""
        try:
            pr = self.repo.get_pull(pr_number)

            # Check if PR is mergeable
            if not pr.mergeable:
                logger.warning(f"PR #{pr_number} is not mergeable")
                return False

            # Check CI status (if applicable)
            commit = pr.head.commit
            statuses = commit.get_statuses()

            # If all checks pass, merge
            if all(s.state == "success" for s in statuses) or statuses.totalCount == 0:
                pr.merge(
                    commit_title=f"Auto-merge: {pr.title}",
                    merge_method="squash"  # or "merge" or "rebase"
                )
                logger.info(f"Auto-merged PR #{pr_number}")

                # Post to Team Bus
                self.post_to_team_bus(f"✅ AiCan Automation Bot auto-merged PR #{pr_number}: {pr.title}")
                return True
            else:
                logger.info(f"PR #{pr_number} has pending/failed checks")
                return False

        except Exception as e:
            logger.error(f"Failed to auto-merge PR #{pr_number}: {e}")
            return False

    def post_to_team_bus(self, message: str):
        """Post update to Team Bus (Issue #216)"""
        try:
            issue = self.repo.get_issue(TEAM_BUS_ISSUE)
            timestamp = datetime.utcnow().isoformat() + "Z"
            comment = f"""## 🤖 AiCan Automation Bot Update

**Timestamp:** {timestamp}
**From:** AiCan Automation Bot (Cloud Run)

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
        """Scan repository for new automation tasks"""
        tasks = []
        try:
            issues = self.repo.get_issues(state="open", labels=[AUTOMATION_LABEL])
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

            logger.info(f"Found {len(tasks)} pending automation tasks")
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

# Global automation bot instance
automation_bot = None

def init_automation_bot():
    """Initialize AiCan Automation Bot (called on startup)"""
    global automation_bot
    try:
        automation_bot = AiCanAutomationBot()
        logger.info("AiCan Automation Bot initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize AiCan Automation Bot: {e}")
        raise

# Background scheduler
def run_scheduler():
    """Run the scheduler in background thread"""
    schedule.every(15).minutes.do(lambda: automation_bot.run_automation_cycle() if automation_bot else None)
    while True:
        schedule.run_pending()
        time.sleep(60)

# FastAPI endpoints
@app.on_event("startup")
async def startup_event():
    """Initialize on startup"""
    init_automation_bot()
    # Start scheduler in background thread
    scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()
    logger.info("Scheduler started")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return JSONResponse({
        "status": "healthy",
        "service": "aican-automation-bot",
        "timestamp": datetime.utcnow().isoformat()
    })

@app.post("/trigger")
async def trigger_automation(background_tasks: BackgroundTasks):
    """Manually trigger automation cycle"""
    if not automation_bot:
        raise HTTPException(status_code=503, detail="AiCan Automation Bot not initialized")

    background_tasks.add_task(automation_bot.run_automation_cycle)
    return {"status": "triggered", "message": "Automation cycle started"}

@app.post("/process-issue/{issue_number}")
async def process_specific_issue(issue_number: int, background_tasks: BackgroundTasks):
    """Process a specific issue"""
    if not automation_bot:
        raise HTTPException(status_code=503, detail="AiCan Automation Bot not initialized")

    try:
        issue = automation_bot.repo.get_issue(issue_number)
        task = JulesTask(
            issue_number=issue.number,
            title=issue.title,
            body=issue.body or "",
            labels=[l.name for l in issue.labels]
        )

        result = automation_bot.process_jules_task(task)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/status")
async def get_status():
    """Get current status"""
    if not automation_bot:
        return {"status": "not_initialized"}

    try:
        tasks = automation_bot.scan_for_tasks()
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
