# Autonomy Workflow - Quick Reference Card

## 🚀 5 Ways to Trigger the Autonomy Workflow

### 1️⃣ **Automatic (Schedule)**
- **When**: Every 30 minutes
- **Action**: None required
- **Use Case**: Continuous background processing

### 2️⃣ **Manual Button (GitHub UI)**
```
GitHub → Actions → "Autonomy Loop" → "Run workflow" button
```

### 3️⃣ **External Systems (API)**
```bash
# General trigger
gh api repos/A-iCan/AiCan_2.0/dispatches \
  -F event_type=autonomy-run \
  -F client_payload='{"source":"cli"}'

# Jules-specific trigger  
gh api repos/A-iCan/AiCan_2.0/dispatches \
  -F event_type=jules-backlog-run \
  -F client_payload='{"priority":"P0"}'
```

### 4️⃣ **Label on Issue/PR**
```bash
# Add any label starting with "auto:"
gh issue edit 123 --add-label auto:run
gh pr edit 456 --add-label auto:process
```

### 5️⃣ **Comment on Issue/PR**
```bash
# Comment with "/run" anywhere
gh issue comment 123 --body "/run"
gh pr comment 456 --body "Please /run this task"
```

---

## 📋 Adding Tasks to Backlog

### Create/Update Backlog File
```bash
cat >> automation/backlog/tasks.jsonl <<'EOF'
{"id":"task-123","title":"Process feature X","priority":"P1","created":"2025-11-05T12:00:00Z"}
EOF

git add automation/backlog/tasks.jsonl
git commit -m "chore: add new task to backlog"
git push
```

### Backlog File Format (JSONL)
```jsonl
{"id":"unique-id","title":"Task description","priority":"P0|P1|P2"}
```

One JSON object per line. Empty lines allowed.

---

## 🔍 Monitoring

### View Recent Runs
```bash
gh run list --workflow=autonomy.yml --limit 5
```

### View Specific Run Logs
```bash
gh run view <RUN_ID> --log
```

### Check Latest Run
```bash
gh run list --workflow=autonomy.yml --limit 1
gh run view $(gh run list --workflow=autonomy.yml --limit 1 --json databaseId -q '.[0].databaseId')
```

---

## 🧪 Testing

### Run Test Suite
```bash
# From repository root
python3 tests/test_autonomy_workflow.py
```

### Simulate Workflow Locally
```bash
# Requires Python 3.8+ (workflow uses Python 3.11)
python3 <<'PY'
import glob, json

for path in glob.glob('automation/backlog/*.jsonl'):
    with open(path) as f:
        for line in f:
            if line := line.strip():
                task = json.loads(line)
                print(f"[AUTONOMY] {task.get('id')}: {task.get('title')}")
PY
```

---

## ⚡ Quick Actions

| Goal | Command |
|------|---------|
| Trigger now via CLI | `gh workflow run autonomy.yml` |
| Trigger via label | `gh issue edit <NUM> --add-label auto:run` |
| Trigger via comment | `gh issue comment <NUM> --body "/run"` |
| Add task to backlog | `echo '{"id":"...","title":"..."}' >> automation/backlog/tasks.jsonl` |
| View workflow runs | `gh run list --workflow=autonomy.yml` |
| Check backlog | `cat automation/backlog/*.jsonl` |

---

## 📖 Full Documentation

See `automation/AUTONOMY_WORKFLOW_GUIDE.md` for:
- Detailed trigger examples
- Integration with external systems
- Security considerations
- Troubleshooting guide
- SOP v24 compliance

---

## 🎯 Key Features

✅ **Zero-prompt automation** - No manual clicking required  
✅ **5 trigger methods** - Schedule, manual, API, labels, comments  
✅ **Concurrency control** - One run per branch at a time  
✅ **Error handling** - Bad JSON gracefully skipped  
✅ **Debug logging** - Full event context in logs  
✅ **Permissions** - Can comment on issues/PRs, read contents  

---

**Quick Start**: Just add a task to `automation/backlog/tasks.jsonl` - the schedule will process it within 30 minutes!
