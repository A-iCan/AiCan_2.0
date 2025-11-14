# Quota State Directory Initialization

**Purpose**: Seed `.github/agent_state/quotas/` with initial state files for distributed-safe compare-and-swap operations  
**Authority**: Distributed Quota Store (orchestrator/services/distributed_quota_store.py)  
**Correlation**: cursor-2-quota-seed-1762314900

---

## Directory Structure

```
.github/agent_state/quotas/
├── README.md (this provides documentation)
├── jules_daily.json (Jules 300-task daily quota)
├── gemini_api.json (Gemini API rate limits)
└── github_actions.json (GitHub Actions minutes)
```

---

## Initial State Files

### 1. Jules Daily Quota

**File**: `.github/agent_state/quotas/jules_daily.json`

**Purpose**: Track Jules daily task usage (300 task limit)

**Initial Content**:
```json
{
  "resource": "jules_daily_tasks",
  "limit": 300,
  "used": 0,
  "remaining": 300,
  "reset_at": "2025-11-06T00:00:00Z",
  "last_updated": "2025-11-05T04:00:00Z",
  "sha": "initial"
}
```

---

### 2. Gemini API Quota

**File**: `.github/agent_state/quotas/gemini_api.json`

**Purpose**: Track Gemini API usage (subscription-covered, monitoring only)

**Initial Content**:
```json
{
  "resource": "gemini_api_requests",
  "limit": 10000,
  "used": 0,
  "remaining": 10000,
  "reset_at": "2025-11-06T00:00:00Z",
  "last_updated": "2025-11-05T04:00:00Z",
  "sha": "initial",
  "notes": "Subscription-covered, no per-request cost"
}
```

---

### 3. GitHub Actions Minutes

**File**: `.github/agent_state/quotas/github_actions.json`

**Purpose**: Track GitHub Actions minutes usage

**Initial Content**:
```json
{
  "resource": "github_actions_minutes",
  "limit": 50000,
  "used": 0,
  "remaining": 50000,
  "reset_at": "2025-12-01T00:00:00Z",
  "last_updated": "2025-11-05T04:00:00Z",
  "sha": "initial",
  "notes": "Team/Enterprise plan minutes"
}
```

---

## Creation Commands

```bash
# Create initial quota files
cd /Users/nguythe/DevAge/projects/AiCan_2.0

cat > .github/agent_state/quotas/jules_daily.json << 'EOF'
{
  "resource": "jules_daily_tasks",
  "limit": 300,
  "used": 0,
  "remaining": 300,
  "reset_at": "2025-11-06T00:00:00Z",
  "last_updated": "2025-11-05T04:00:00Z",
  "sha": "initial"
}
EOF

cat > .github/agent_state/quotas/gemini_api.json << 'EOF'
{
  "resource": "gemini_api_requests",
  "limit": 10000,
  "used": 0,
  "remaining": 10000,
  "reset_at": "2025-11-06T00:00:00Z",
  "last_updated": "2025-11-05T04:00:00Z",
  "sha": "initial",
  "notes": "Subscription-covered, no per-request cost"
}
EOF

cat > .github/agent_state/quotas/github_actions.json << 'EOF'
{
  "resource": "github_actions_minutes",
  "limit": 50000,
  "used": 0,
  "remaining": 50000,
  "reset_at": "2025-12-01T00:00:00Z",
  "last_updated": "2025-11-05T04:00:00Z",
  "sha": "initial",
  "notes": "Team/Enterprise plan minutes"
}
EOF

echo "✅ Quota state files created"
```

---

## Compare-and-Swap Integration

### How Distributed Quota Store Uses These Files

**From**: `orchestrator/services/distributed_quota_store.py`

**Process**:
1. Read current quota file via GitHub Contents API (gets SHA)
2. Increment `used` field locally
3. Write back with SHA check (compare-and-swap)
4. If SHA mismatch (race condition): Retry with fresh read

**Example**:
```python
# Pseudocode from distributed_quota_store.py
current = github_api.get_content('.github/agent_state/quotas/jules_daily.json')
current_sha = current['sha']
data = json.loads(current['content'])

# Increment usage
data['used'] += 1
data['remaining'] -= 1
data['last_updated'] = now()

# Atomic write with SHA check
github_api.update_content(
    path='.github/agent_state/quotas/jules_daily.json',
    content=json.dumps(data),
    sha=current_sha  # Will fail if SHA changed (race detected)
)
```

---

## Monitoring and Alerts

### Usage Monitor Workflow

**Workflow**: Should create `usage-monitor.yml` (currently missing)

**Schedule**: Hourly

**Actions**:
1. Read all quota files
2. Calculate usage percentages
3. Alert if any resource > 80 percent
4. Log to telemetry

**Alert Thresholds**:
- 80 percent → Warning (Team Bus notification)
- 90 percent → Critical (Issue created)
- 100 percent → Hard stop (dispatch halted)

---

## Reset Logic

### Daily Reset (Jules)

**Trigger**: Cron job at midnight UTC

**Action**:
```python
# Reset jules_daily.json
data = {
    "resource": "jules_daily_tasks",
    "limit": 300,
    "used": 0,  # Reset to zero
    "remaining": 300,  # Reset to limit
    "reset_at": (now() + timedelta(days=1)).isoformat(),
    "last_updated": now().isoformat(),
    "sha": current_sha
}
```

### Monthly Reset (GitHub Actions)

**Trigger**: First day of month

**Action**: Reset `github_actions.json` usage counters

---

## Guardrails

**Fail Open**: If quota file read fails, allow operation but log error

**Fail Closed**: If quota limit reached, halt dispatch (do not allow overrun)

**Audit Trail**: All quota updates logged to telemetry

**Human Override**: Repository admin can manually adjust quotas in emergency

---

**Authority**: Standard Operating Procedure v24.1, Delegation Framework  
**Implementation**: DistributedQuotaStore (orchestrator/services/distributed_quota_store.py)  
**Compliance**: Event-Driven, Race-Free, Auditable

