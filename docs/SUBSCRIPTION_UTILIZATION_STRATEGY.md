# Google Ultra Subscription Maximization Strategy

**Authority:** Standard Operating Procedure v24.1  
**Policy:** Subscription-First (zero marginal cost)  
**Updated:** 2025-11-06

---

## Google Ultra Subscription via Jules

**Capacity:** 300 tasks/day per Google Labs Jules  
**Current Utilization:** 128 active sessions (A-iCan/AiCan_2.0 repo)  
**Cost:** $0 (included in subscription)

### Agents Using Jules (Google Ultra):

**1. TU-Orchestrator (Master Orchestrator Tu)**
- **Primary Model:** Jules (Google Ultra subscription)
- **Secondary Model:** Gemini 2.5 Pro (gemini-exp-1206) via direct API
- **Use Cases:** CEO-level strategic tasks, multi-agent coordination
- **Routing:** Jules FIRST (subscription), Gemini API fallback

**2. Google Gemini Subagent (GGsa)**
- **Primary Model:** Jules (Google Ultra subscription)
- **Secondary Model:** Gemini 2.5 Pro (gemini-exp-1206) via direct API
- **Use Cases:** Strategic coordination, crisis management
- **Routing:** Jules FIRST (subscription), Gemini API fallback

---

## Routing Strategy (Subscription-First)

### Tier 1: Jules (Google Ultra - ALWAYS PREFER)
```python
if task.complexity == "high" or task.requires_multimodal:
    # Use Jules (Google Ultra subscription - zero marginal cost)
    result = jules_client.create_task(task)
```

**Advantages:**
- Zero marginal cost (subscription included)
- 128/300 daily quota available (43% utilized)
- Multimodal support
- Long context (1M+ tokens)

### Tier 2: Gemini 2.5 Pro API (Direct - For Simple Tasks)
```python
elif task.complexity == "low" and not task.requires_multimodal:
    # Use direct Gemini API for quick tasks
    result = gemini_model.generate_content(task.prompt)
```

**Advantages:**
- Fast response (<2s for simple queries)
- No Jules quota consumption
- Good for routine operations

---

## Model Configurations

### TU-Orchestrator (Master Orchestrator Tu)
```python
Primary: JulesClient (Google Ultra subscription)
Secondary: gemini-exp-1206 (Gemini 2.5 Pro - Dec 2024)
Routing: Subscription-first, API fallback
```

### Google Gemini Subagent (GGsa)
```python
Primary: JulesClient (Google Ultra subscription)
Secondary: gemini-exp-1206 (Gemini 2.5 Pro - Dec 2024)
Routing: Subscription-first, API fallback
```

### All Other Agents
```python
Claude Code: claude-3-5-sonnet-20241022 (Anthropic subscription)
Claude Developer: claude-3-5-haiku-20241022 (Anthropic subscription)
ChatGPT: gpt-4-turbo (OpenAI subscription)
Cursor: claude-3-5-sonnet-20241022 (Anthropic subscription)
GitHub Copilot: copilot (GitHub subscription)
```

---

## Utilization Targets

**Google Ultra (Jules):**
- **Current:** 128/300 tasks (43%)
- **Target:** 240+/300 tasks (80%+)
- **Opportunity:** 172 tasks/day unused capacity

**Strategy to Max Subscription:**
1. Route ALL strategic tasks to Jules FIRST
2. Route multimodal tasks to Jules (unique capability)
3. Use Gemini API only for simple, fast operations
4. Monitor daily utilization via Jules UI
5. Adjust routing thresholds to hit 80%+ target

---

## Implementation Status

**✅ Configured:**
- TU-Orchestrator: Jules + Gemini 2.5 Pro (gemini-exp-1206)
- Google Gemini Subagent: Jules + Gemini 2.5 Pro (gemini-exp-1206)
- Subscription-first routing logic
- Dual-path architecture (subscription primary, API fallback)

**✅ Running:**
- 6 Core Subagents operational
- TU-Orchestrator active (CEO-level)
- Dashboard on port 8002
- All with latest SDKs

---

## Metrics to Track

**Daily:**
- Jules tasks consumed / 300 quota
- Gemini API calls (should be minimal)
- Cost per task (target: $0 via subscription)
- Subscription utilization % (target: 80%+)

**Weekly:**
- Unused Jules capacity (target: <20%)
- API fallback frequency (target: <10%)
- Overall subscription ROI

---

## Next Phase: Utilization Monitoring

**Create:** Jules utilization dashboard widget
- Real-time session count
- Daily quota tracking (X/300)
- Cost savings calculation
- Subscription efficiency score

**Target:** Max out Google Ultra subscription (240+/300 tasks/day)

---

**Authority:** Subscription-First Policy (Standard Operating Procedure v24.1)  
**Status:** CONFIGURED - Ready to maximize Google Ultra subscription

