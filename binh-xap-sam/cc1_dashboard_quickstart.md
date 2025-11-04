# CC1 Dashboard + Subagents Launch - Quick Reference

## 🚀 Quick Deploy (CC1)

### Step 1: Deploy Dashboard (Manual - 5 min)

1. Go to: https://dashboard.render.com
2. Click "New +" → "Web Service"
3. Connect repo: `teano-uTTu-9788/AiCan_2.0`
4. Render auto-detects `.render/render.yaml`
5. Click "Create Web Service"
6. Wait ~3-5 minutes for build

Expected URL: `https://aican-monitoring-dashboard.onrender.com`

### Step 2: Verify Dashboard (1 min)

```bash
# Check if live
curl -I https://aican-monitoring-dashboard.onrender.com | head -1
# Expected: HTTP/2 200
```

### Step 3: Check Subagent Health (2 min)

```bash
# Run the prepared script
cd /Users/nguythe/DevAge
bash scripts/cc1_launch_dashboard_and_subagents.sh

# Or manual check:
ps aux | grep -E "CCs_|cus_|cgs_|taa|tu_agent" | grep -v grep | wc -l
```

### Step 4: Post Status to Bus + Issue (2 min)

```bash
# Copy live URL and post to:
# 1. bus/outbox/bus_outbox.jsonl (JSON format)
# 2. GitHub Issue #216 (comment)

gh issue comment 216 --repo teano-uTTu-9788/AiCan_2.0 --body "✅ Dashboard live: https://aican-monitoring-dashboard.onrender.com
Subagents verified: <count> running"
```

---

## 📊 System Inventory

### Core Agents (5)
- **CD** - Claude Desktop (Strategic Orchestrator)
- **CU** - Cursor IDE (Lead Developer)
- **CG** - ChatGPT (Research & Monetization)
- **CC** - Claude Code (Infrastructure)
- **GG** - Google Gemini (Research & Content)

### Subagents (52 registered)
- CC operational: 17
- CU operational: 4
- CG operational: 2
- TAA validation: 28
- Tu orchestrator: 1

### Key Files
- Agent Registry: `devage-platform/coordination/agents_registry.json`
- Subagent Inventory: `experiments/s23g/subagent_inventory.json`
- Render Config: `projects/AiCan_2.0/.render/render.yaml`
- Launch Script: `scripts/cc1_launch_dashboard_and_subagents.sh`

---

## ✅ Success Criteria

- [ ] Dashboard deployed to Render
- [ ] Dashboard returns HTTP 200
- [ ] Subagent processes verified
- [ ] Live URL posted to bus
- [ ] Live URL posted to Issue #216
- [ ] Status posted with subagent health

---

**Total Time:** ~10-15 minutes  
**Coordination:** Issue #216  
**Framework:** SOP v22.2 + C³ Protocol
