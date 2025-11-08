# SOP v25.1: OPERATIONAL PROCEDURES

**Version:** 25.1 | **Status:** ACTIVE | **Type:** OPERATIONAL ONLY  

**Effective:** 2025-11-07 | **Authority:** Claude.md CONTEXT Framework

---

## BEFORE EVERY TASK

```bash
# 1. Read Team Bus (current state)
curl -s https://api.github.com/repos/A-iCan/AiCan_2.0/issues/525/comments?per_page=5

# 2. Ground claim (Google Ultra primary)
python3 ~/DevAge/scripts/ground_claim.py \
  --claim="your factual claim" \
  --sources="repo,docs,bus" \
  --provider="google_ultra" \
  --min_confidence=0.70

# 3. Select model (subscription-first)
python3 ~/DevAge/scripts/select_model.py \
  --task_type="grounding|reasoning|content|code" \
  --complexity="0.0-1.0"

# 4. Post ACK with correlation_id
python3 ~/DevAge/tools/bus_atomic.py post \
  --type="ACK" \
  --correlation_id="purpose-agent-$(date +%Y%m%d)-$(openssl rand -hex 2)" \
  --grounded_sources="[url1,url2]" \
  --confidence=0.85

# 5. Execute task

# 6. Post COMPLETE
python3 ~/DevAge/tools/bus_atomic.py post \
  --type="COMPLETE" \
  --correlation_id="same-as-ack"
```

---

## START SUBAGENT

```bash
cd ~/DevAge

# Start agent daemon
nohup python3 agents/{agent_name}.py \
  > logs/{agent_name}_$(date +%s).log 2>&1 &

# Save PID
echo $! > ~/.{agent_name}_pid

# Verify running
ps -p $(cat ~/.{agent_name}_pid) && echo "Running" || echo "Failed"
```

---

## STOP SUBAGENT

```bash
# Graceful shutdown
kill -TERM $(cat ~/.{agent_name}_pid)

# Wait 10 seconds
sleep 10

# Force kill if still running
kill -9 $(cat ~/.{agent_name}_pid) 2>/dev/null

# Clean PID file
rm ~/.{agent_name}_pid
```

---

## DEPLOY WITH CANARY

```bash
# 1. Deploy 10% traffic
./scripts/deploy_canary.sh \
  --component={component_name} \
  --traffic=0.10

# 2. Monitor 5 minutes (auto-rollback if error_rate>5% or latency_p95>360ms)
./scripts/collect_golden_signals.py \
  --watch \
  --duration=300 \
  --rollback_trigger="error_rate>0.05|latency_p95>360"

# 3. Promote to 100% (if monitoring passed)
./scripts/deploy_canary.sh \
  --component={component_name} \
  --traffic=1.0

# 4. Post deployment status
python3 ~/DevAge/tools/bus_atomic.py post \
  --type="DEPLOYMENT_COMPLETE" \
  --correlation_id="deploy-cd-$(date +%Y%m%d)-$(openssl rand -hex 2)"
```

---

## ROLLBACK DEPLOYMENT

```bash
# Emergency rollback
./scripts/rollback.sh \
  --component={component_name} \
  --to_version={previous_version}

# Verify rollback
curl -s http://localhost:5001/health | grep '"status":"ok"'

# Post incident report
python3 ~/DevAge/tools/bus_atomic.py post \
  --type="ROLLBACK_COMPLETE" \
  --correlation_id="rollback-cd-$(date +%Y%m%d)-$(openssl rand -hex 2)" \
  --reason="error_rate>5%"
```

---

## VALIDATE H₀M (n≥300, p<0.01)

```bash
# Run statistical validation
python3 ~/DevAge/scripts/h0m_validate.py \
  --experiment={experiment_name} \
  --sample_size=300 \
  --significance=0.01 \
  --zero_regression=true

# Output format:
# {
#   "h0m_passed": true,
#   "n": 315,
#   "p_value": 0.0044,
#   "regression_detected": false
# }
```

---

## GROUND CLAIM (GOOGLE ULTRA)

```bash
# Use Google Ultra Deep Research (subscription)
python3 << 'EOF'
import google.generativeai as genai
import os
import json

genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
model = genai.GenerativeModel("gemini-2.0-flash-exp")

prompt = """
TASK: Verify factual claim with evidence.

CLAIM: "{YOUR_CLAIM_HERE}"

SOURCES:
1. /home/runner/work/AiCan_2.0/AiCan_2.0
2. ./docs/
3. https://github.com/A-iCan/AiCan_2.0/issues/525

OUTPUT JSON:
{
  "verified": true|false,
  "confidence": 0.0-1.0,
  "sources": ["url1", "url2"],
  "evidence": "brief quote"
}

MINIMUM CONFIDENCE: 0.70
"""

response = model.generate_content(prompt)
result = json.loads(response.text)

if result["confidence"] >= 0.70:
    print("✅ GROUNDED:", result)
else:
    print("❌ UNVERIFIED:", result)
EOF
```

---

## JULES REASONING (CLAUDE MAX)

```bash
# Use Jules (Claude Max subscription, 300 tasks/day)
python3 << 'EOF'
from anthropic import Anthropic
import json
import os

# Check rate limit first
with open("/home/runner/.jules_usage.json") as f:
    usage = json.load(f)
    if usage["count"] >= 300:
        print("❌ RATE LIMIT: Jules 300/day exhausted")
        exit(1)

# Call Claude Max via Jules
client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
response = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=4096,
    messages=[{
        "role": "user",
        "content": "{YOUR_REASONING_TASK}"
    }]
)

print(response.content[0].text)

# Increment counter
usage["count"] += 1
with open("/home/runner/.jules_usage.json", "w") as f:
    json.dump(usage, f)
EOF
```

---

## EMERGENCY PROCEDURES

### Stop All Agents

```bash
pkill -f "python.*agent"
ps aux | grep agent  # verify stopped
```

### Emergency Rollback

```bash
./scripts/rollback.sh --emergency --all_components
```

### Check System Health

```bash
# API server
curl -s http://localhost:5001/health

# Team Bus #525 (ONLY coordination channel)
gh issue view 525 -R A-iCan/AiCan_2.0 --json comments | jq '.comments[-10:]'

# Agent status
ps aux | grep -E "master_orchestrator|pr_creator|deployment_agent"

# Disk space
df -h | grep -E "/$|/home"

# Memory
free -h
```

---

## QUICK REFERENCE

### Priority Levels

- **P0:** Security/Production (immediate)
- **P1:** Performance/Features (24hr)
- **P2:** Quality/Refactor (7d)

### Golden Signals Thresholds

| Signal | Target | Alert | Rollback |
|--------|--------|-------|----------|
| Latency P95 | <300ms | >330ms | >360ms |
| Error Rate | <1% | >2% | >5% |
| CPU | <80% | >90% | >95% |

### Subscription Usage Check

```bash
# Google Ultra (unlimited)
echo "Google Ultra: Flat rate \$260/mo"

# Claude Max Jules (300/day)
cat /home/runner/.jules_usage.json

# ChatGPT Team (unlimited)
echo "ChatGPT Team: Flat rate \$30/mo"

# API fallback usage
python3 ~/DevAge/scripts/check_api_usage.py --target="<\$50/mo"
```

### File Locations

```
~/DevAge/
├── agents/          # Subagent daemons
├── scripts/         # Operational scripts
├── tools/           # Bus utilities
├── logs/            # Agent logs
└── Team Bus: GitHub Issue #525 (ONLY coordination channel)
```

**NO LOCAL BUS FILES** - All coordination through Team Bus #525 only.

---

## MAINTENANCE SCHEDULE

**Daily:**
- Check Jules usage: `cat /home/runner/.jules_usage.json`
- Check API costs: `python3 ~/DevAge/scripts/check_api_usage.py`
- Review error logs: `grep ERROR ~/DevAge/logs/*.log`

**Weekly:**
- Rotate logs: `./scripts/rotate_logs.sh`
- Validate H₀M: `python3 ~/DevAge/scripts/h0m_validate.py`
- Review PR backlog: `gh pr list --limit 20`

**Monthly:**
- Cost analysis: Subscriptions ($490) + API (<$50) = ~$540/mo
- Update Claude.md: Review CONTEXT framework
- Security audit: Run CodeQL + dependency scan

---

**Owner:** AiCan DSM Operations Team  
**Last Updated:** 2025-11-07  
**Next Review:** 2025-12-07

