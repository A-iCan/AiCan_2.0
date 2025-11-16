# Team Bus Agent Deployment

Production deployment configurations for Team Bus Polling Agent.

**Based on:** [K/I/O Analysis](../../docs/bus/TEAM_BUS_KIO_ANALYSIS.md)
**Authority:** CC (Claude Code)
**SOP Version:** v25.1

---

## Deployment Options

### Option 1: Cloud Run (Recommended for GCP)

**Why Cloud Run:**
- Serverless (no infrastructure management)
- Auto-scaling (0 to N instances)
- Integrated with Cloud Scheduler (cron)
- Built-in monitoring (Cloud Logging, Cloud Monitoring)

**Prerequisites:**
1. GCP project with billing enabled
2. GitHub token stored in Secret Manager
3. Service account with permissions:
   - `run.jobs.run`
   - `secretmanager.versions.access`
   - `logging.logEntries.create`

**Deploy:**

```bash
# Set project
export PROJECT_ID="your-gcp-project"
gcloud config set project $PROJECT_ID

# Create GitHub token secret
echo -n "ghp_YOUR_TOKEN" | gcloud secrets create GITHUB_TOKEN --data-file=-

# Build and deploy
gcloud builds submit --config deploy/team_bus/cloudbuild.yaml

# Verify deployment
gcloud run jobs describe team-bus-agent --region us-central1
gcloud scheduler jobs describe team-bus-agent-schedule --location us-central1
```

**Trigger Manually:**

```bash
gcloud run jobs execute team-bus-agent --region us-central1
```

**View Logs:**

```bash
gcloud logging read "resource.type=cloud_run_job AND resource.labels.job_name=team-bus-agent" --limit 50 --format json
```

---

### Option 2: Systemd (On-Prem / Bare Metal)

**Why Systemd:**
- No cloud dependencies
- Low latency (local execution)
- Fine-grained control
- Works on any Linux system

**Prerequisites:**
1. Python 3.10+
2. GitHub CLI (`gh`) authenticated
3. AiCan codebase at `/opt/aican`

**Install:**

```bash
# Copy service files
sudo cp deploy/team_bus/systemd/team-bus-agent.service /etc/systemd/system/
sudo cp deploy/team_bus/systemd/team-bus-agent.timer /etc/systemd/system/

# Reload systemd
sudo systemctl daemon-reload

# Enable and start timer
sudo systemctl enable team-bus-agent.timer
sudo systemctl start team-bus-agent.timer

# Verify
systemctl status team-bus-agent.timer
systemctl list-timers team-bus-agent.timer
```

**Trigger Manually:**

```bash
sudo systemctl start team-bus-agent.service
```

**View Logs:**

```bash
journalctl -u team-bus-agent.service -f
```

**Disable:**

```bash
sudo systemctl stop team-bus-agent.timer
sudo systemctl disable team-bus-agent.timer
```

---

### Option 3: Kubernetes (Enterprise Scale)

**Prerequisites:**
1. Kubernetes cluster (GKE, EKS, AKS, etc.)
2. Helm 3+

**Deploy:**

```bash
# Install via Helm
helm install team-bus-agent deploy/team_bus/helm/ \
  --set image.tag=latest \
  --set github.token=$(cat ~/.gh_token) \
  --set github.repo=A-iCan/AiCan_2.0 \
  --set github.issueNumber=216

# Verify
kubectl get cronjobs
kubectl get pods -l app=team-bus-agent

# View logs
kubectl logs -l app=team-bus-agent --tail=100 -f
```

---

## Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `GITHUB_REPO` | GitHub repository (owner/name) | `A-iCan/AiCan_2.0` | Yes |
| `TEAM_BUS_ISSUE_NUMBER` | Issue number for Team Bus | `216` | Yes |
| `TEAM_BUS_POLL_INTERVAL` | Seconds between polls | `300` (5 min) | No |
| `GITHUB_TOKEN` | GitHub fine-grained PAT | - | Yes |

### GitHub Token Permissions

**Fine-Grained PAT (Recommended):**
- Repository access: `A-iCan/AiCan_2.0`
- Permissions:
  - Issues: **Read and write**
  - Metadata: **Read-only**

**Create Token:**
1. Go to https://github.com/settings/tokens?type=beta
2. Click "Generate new token"
3. Set repository: `A-iCan/AiCan_2.0`
4. Set permissions: Issues (Read and write)
5. Set expiration: 90 days (or "No expiration" for production)
6. Generate token and save securely

---

## Monitoring

### Health Check

```bash
# Cloud Run
gcloud run jobs executions describe EXECUTION_ID --region us-central1

# Systemd
systemctl status team-bus-agent.service

# Check state file
cat /opt/aican/.team_bus_state.json | jq
```

### Metrics

**Key Metrics:**
1. **Commands Processed:** Total BUS commands dispatched
2. **Poll Latency:** Time to fetch and process comments
3. **Error Rate:** % of failed command dispatches
4. **State Persistence:** Last processed comment ID

**View Metrics (Cloud Run):**
```bash
gcloud monitoring time-series list \
  --filter='resource.type="cloud_run_job" AND resource.labels.job_name="team-bus-agent"' \
  --format=json
```

**View Metrics (Systemd):**
```bash
journalctl -u team-bus-agent.service --since "1 hour ago" | grep "Team Bus polling cycle complete"
```

---

## Troubleshooting

### Issue: "Permission denied" when posting comment

**Cause:** GitHub token lacks `issues:write` permission

**Fix:**
1. Regenerate token with correct permissions
2. Update secret (Cloud Run) or environment variable (systemd)
3. Restart service

### Issue: "Last comment ID not persisting"

**Cause:** State file not writable

**Fix (Cloud Run):**
- State should be in Firestore (not local file)
- TODO: Implement Firestore backend

**Fix (Systemd):**
```bash
sudo chown aican:aican /opt/aican/.team_bus_state.json
sudo chmod 644 /opt/aican/.team_bus_state.json
```

### Issue: "Rate limit exceeded" (GitHub API)

**Cause:** Polling too frequently

**Fix:**
1. Increase `TEAM_BUS_POLL_INTERVAL` to 600 (10 min)
2. Use GitHub App instead of PAT (higher rate limits)

### Issue: "Bus messages not reaching orchestrator"

**Cause:** Orchestrator-bus integration not running

**Fix:**
1. Deploy orchestrator-bus integration:
   ```bash
   python -m aican.orchestration.bus_integration
   ```
2. Verify bus file is writable:
   ```bash
   ls -la DevAge/bus/message_bus.jsonl
   ```

---

## Security

### Secrets Management

**Cloud Run:**
- Use Secret Manager (never env vars)
- Rotate secrets every 90 days
- Limit service account permissions

**Systemd:**
- Store token in `/etc/aican/secrets/github_token`
- Set permissions: `chmod 600 /etc/aican/secrets/github_token`
- Use systemd `EnvironmentFile` directive

### Network Security

**Cloud Run:**
- Enable VPC connector for private networking
- Use Cloud Armor for DDoS protection

**Systemd:**
- Configure firewall (ufw/iptables)
- Use private network for bus file storage

---

## Cost Optimization

**Cloud Run:**
- Use `--max-retries=1` to avoid retry storms
- Set `--task-timeout=5m` to prevent runaway jobs
- Use `--cpu=1` and `--memory=512Mi` (sufficient for polling)

**Expected Monthly Cost:**
- Cloud Run job: $0 (within free tier)
- Cloud Scheduler: $0.10/month (1 job)
- Cloud Logging: $0.50/month (50MB logs)
- **Total: ~$0.60/month**

---

## Next Steps

1. **Enable BigQuery Logging:**
   - Implement `BigQueryLogger` in `financial_guardrails.py`
   - Create dataset: `aican_prod`
   - Create table: `agent_runs`

2. **Add Alerting:**
   - Cloud Monitoring alert on error rate >5%
   - Email notification on P0 rejections
   - PagerDuty integration for incidents

3. **Scale to Multi-Region:**
   - Deploy to `us-central1`, `us-east1`, `europe-west1`
   - Use Firestore multi-region for state
   - Add load balancer for HA

4. **Implement Firestore Backend:**
   - Replace JSON file state with Firestore
   - Enable multi-instance coordination
   - Add distributed locking

---

**Documentation:** [K/I/O Analysis](../../docs/bus/TEAM_BUS_KIO_ANALYSIS.md)
**Support:** Post in Issue #216
**Version:** 1.0 (2025-11-15)
