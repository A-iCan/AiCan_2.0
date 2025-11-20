# Jules Bot - Cloud Run Automation Service

Autonomous GitHub automation service that monitors issues, generates code with Claude AI, and automatically creates and merges pull requests.

## Features

- 🤖 **Auto-Create PR**: Automatically creates PRs from Jules-labeled issues
- 🔀 **Auto-Merge**: Automatically merges PRs when CI checks pass
- 🧠 **Claude AI Integration**: Uses Claude Sonnet 4 for code generation
- 📊 **Team Bus Integration**: Posts updates to Issue #216
- 🔐 **Secure**: Uses GCP Secret Manager for credentials
- ⚡ **Scalable**: Deployed on Google Cloud Run

## Architecture

```
GitHub Issues (with jules label)
    ↓
Jules Bot Service (Cloud Run)
    ↓
Claude AI (Code Generation)
    ↓
GitHub API (Create Branch → Commit → Create PR → Auto-Merge)
    ↓
Team Bus (Issue #216 - Status Updates)
```

## Deployment

### Prerequisites

1. GCP Project: `gen-lang-client-0749691400`
2. Secrets in GCP Secret Manager:
   - `GH_TOKEN`: GitHub Personal Access Token
   - `anthropic-api-key`: Anthropic API Key

### Deploy Jules Bot

```bash
# From repository root
cd ~/AiCan_2.0

# Build and deploy using Cloud Build
gcloud builds submit \
  --project=gen-lang-client-0749691400 \
  --config=jules-bot/cloudbuild-jules.yaml \
  --async

# Check deployment status
gcloud builds list --project=gen-lang-client-0749691400 --limit=5

# Get Cloud Run service URL
gcloud run services describe jules-bot \
  --region=us-central1 \
  --project=gen-lang-client-0749691400 \
  --format='value(status.url)'
```

## Usage

### Automatic Mode (Default)

Jules Bot runs on a 15-minute schedule automatically:
- Scans for open issues with `jules` label
- Processes each task
- Creates PRs
- Auto-merges when checks pass

### Manual Trigger

```bash
# Trigger automation cycle manually
curl -X POST https://jules-bot-[HASH].run.app/trigger

# Process specific issue
curl -X POST https://jules-bot-[HASH].run.app/process-issue/1234

# Check status
curl https://jules-bot-[HASH].run.app/status
```

### Creating Jules Tasks

Create a GitHub issue with:

1. **Label**: `jules`
2. **Configuration Block** (in issue body):

```json
{
  "sourceContext": {
    "source": "sources/github/A-iCan/AiCan_2.0",
    "githubRepoContext": {
      "startingBranch": "main"
    }
  },
  "automationMode": "AUTO_CREATE_PR"
}
```

### Example Issue

```markdown
## Task: Add Health Check Endpoint

### Description
Create a /health endpoint that returns system status.

### Requirements
- FastAPI endpoint at /health
- Return JSON with status, timestamp, version
- Include basic system metrics
- Add unit tests

### Jules Configuration
\`\`\`json
{
  "sourceContext": {
    "source": "sources/github/A-iCan/AiCan_2.0",
    "githubRepoContext": {
      "startingBranch": "main"
    }
  },
  "automationMode": "AUTO_CREATE_PR"
}
\`\`\`
```

## API Endpoints

- `GET /health` - Health check
- `GET /status` - Current status and pending tasks
- `POST /trigger` - Manually trigger automation cycle
- `POST /process-issue/{issue_number}` - Process specific issue

## Configuration

### Environment Variables

- `GCP_PROJECT_ID`: GCP Project ID (default: gen-lang-client-0749691400)
- `PORT`: Service port (default: 8080)

### Secrets (GCP Secret Manager)

- `GH_TOKEN`: GitHub Personal Access Token with repo permissions
- `anthropic-api-key`: Anthropic API key for Claude access

## Monitoring

### Logs

```bash
# View Cloud Run logs
gcloud logging read \
  "resource.type=cloud_run_revision AND resource.labels.service_name=jules-bot" \
  --limit=50 \
  --format=json \
  --project=gen-lang-client-0749691400
```

### Metrics

```bash
# Check service status
curl https://jules-bot-[HASH].run.app/health

# View pending tasks
curl https://jules-bot-[HASH].run.app/status
```

## Workflow

1. **Issue Created**: User creates issue with `jules` label
2. **Detection**: Jules Bot detects new task (15-min cycle or manual trigger)
3. **Code Generation**: Claude AI generates code based on task description
4. **Branch Creation**: New branch created (jules/issue-{number}-{timestamp})
5. **Commit**: Code committed to branch
6. **PR Creation**: Pull request created automatically
7. **Auto-Merge**: PR merged when CI checks pass
8. **Team Bus Update**: Status posted to Issue #216

## Troubleshooting

### Jules Bot not processing tasks

1. Check service is running:
   ```bash
   gcloud run services describe jules-bot --region=us-central1
   ```

2. View logs:
   ```bash
   gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=jules-bot" --limit=20
   ```

3. Manually trigger:
   ```bash
   curl -X POST https://jules-bot-[HASH].run.app/trigger
   ```

### PRs not being created

- Verify `jules` label on issue
- Check Jules configuration block in issue body
- Ensure GH_TOKEN has correct permissions
- View logs for error messages

### Auto-merge not working

- Verify CI checks are configured
- Check PR mergeable status
- Ensure no merge conflicts
- Review auto-merge logic in logs

## Security

- Service uses GCP Secret Manager for credentials
- GitHub token has minimal required permissions
- Cloud Run service can be configured as private
- All API calls are logged

## Cost Optimization

- Min instances: 1 (configurable)
- Max instances: 3
- CPU: 1 vCPU
- Memory: 1 GiB
- Estimated cost: ~$10-20/month (with 1 min instance)

## Future Enhancements

- [ ] Webhook support for instant processing
- [ ] More sophisticated auto-merge criteria
- [ ] Code review integration
- [ ] Test execution before merge
- [ ] Slack/Discord notifications
- [ ] Multi-repository support
- [ ] Custom code generation templates

## Support

For issues or questions:
- Create issue with `jules-bot` label
- Post to Team Bus (Issue #216)
- Check Cloud Run logs
