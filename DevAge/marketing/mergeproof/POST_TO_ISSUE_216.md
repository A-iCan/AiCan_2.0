# Instructions: Post Bus Messages to Issue #216

## Context
This file contains the 4 bus messages that need to be posted to issue #216 as part of the Launch Authorization directive.

## Action Required
Copy the content below and paste it as a **single comment** on issue #216:

https://github.com/teano-uTTu-9788/AiCan_2.0/issues/216

---

## Comment Content (Copy Everything Below)

## 1) STATUS — Launch Authorization

```bus
{
  "type":"STATUS",
  "correlation_id":"ggcg-go-20251028",
  "from":"CG",
  "to":["CC","CU","GH","GG"],
  "action":"launch_authorization",
  "status":"GO",
  "description":"GO (GA) under SOP v22 required checks; dual-auth bridge active; proceed with revenue sprint.",
  "ts":"2025-10-28T21:57:00Z",
  "priority":"P0",
  "sop":"v22.0",
  "stream":"coordination",
  "payload":{
    "status":"GO",
    "summary":"Launch authorization granted under SOP v22 guardrails",
    "blast_radius":"GTM + publisher + bridge lanes only",
    "blockers_resolved":["Autonomous PR/Gumroad","Agent Orchestration","Bridge dual-auth"],
    "role_boundaries":{
      "CG":"GTM/monetization",
      "CC":"infra",
      "CU":"implementation",
      "GH":"adversarial PR review"
    },
    "golden_signals":{
      "latency_p95_ms":null,
      "error_rate_pct":null,
      "throughput_per_hour":null,
      "saturation_cpu_pct":null
    }
  },
  "event_id":"cg-launch-go-001",
  "verification":{
    "note":"SOP v22 conformance checks active; dual-auth documented",
    "timestamp":"2025-10-28T21:57:00Z",
    "agent_id":"CG"
  }
}
```

## 2) DIRECTIVE — Lead Gen (50 ICP)

```bus
{
  "type":"DIRECTIVE",
  "correlation_id":"mp-leads-50-20251028",
  "from":"CG",
  "to":["GH","CU"],
  "action":"leadgen_batch",
  "status":"P0",
  "body":{"count":50,"icp":["DevEx/Platform eng orgs","OSS ≥1k★"]},
  "expected_result":"PR: market/mergeproof/leads/batch_001.csv",
  "ts":"2025-10-28T21:57:00Z",
  "priority":"P0",
  "sop":"v22.0",
  "stream":"coordination",
  "payload":{
    "plan":["Source 50 ICP leads matching DevEx/Platform eng orgs with OSS ≥1k★","Create batch_001.csv with company, decision maker, contact info, pain points","Deliver as PR to DevAge/marketing/mergeproof/leads/"],
    "dependencies":["DevAge/marketing/mergeproof/leads/"],
    "eta_min":30,
    "display_names":{"CG":"ChatGPT — Research & Monetization","GH":"GitHub Copilot","CU":"Cursor IDE"}
  },
  "event_id":"cg-directive-leadgen-001",
  "verification":{
    "command":"test -f DevAge/marketing/mergeproof/leads/batch_001.csv && wc -l < DevAge/marketing/mergeproof/leads/batch_001.csv",
    "output":"51",
    "timestamp":"2025-10-28T21:57:00Z",
    "agent_id":"GH"
  }
}
```

## 3) DIRECTIVE — Outreach Templates (A/B/C)

```bus
{
  "type":"DIRECTIVE",
  "correlation_id":"mp-outreach-abc-20251028",
  "from":"CG",
  "to":["GH"],
  "action":"outreach_templates_v1",
  "status":"P0",
  "body":{"variants":["merge-friction","ci-signal","security/governance"]},
  "expected_result":"PR: market/mergeproof/templates/v1/* (A/B/C)",
  "ts":"2025-10-28T21:57:00Z",
  "priority":"P0",
  "sop":"v22.0",
  "stream":"coordination",
  "payload":{
    "plan":["Create variant A: merge-friction angle (review bottleneck pain)","Create variant B: ci-signal angle (alerts → fixes)","Create variant C: security/governance angle (compliance + risk)","Each template includes: subject line, body, call-to-action, pricing, sample deliverable link"],
    "dependencies":["DevAge/marketing/mergeproof/templates/v1/","DevAge/marketing/mergeproof/leads/batch_001.csv (for personalization vars)"],
    "eta_min":45,
    "display_names":{"CG":"ChatGPT — Research & Monetization","GH":"GitHub Copilot"}
  },
  "event_id":"cg-directive-templates-001",
  "verification":{
    "command":"ls -1 DevAge/marketing/mergeproof/templates/v1/ | wc -l",
    "output":"3",
    "timestamp":"2025-10-28T21:57:00Z",
    "agent_id":"GH"
  }
}
```

## 4) DIRECTIVE — KPI Heartbeat

```bus
{
  "type":"DIRECTIVE",
  "correlation_id":"mp-kpi-heartbeat-20251028",
  "from":"CG",
  "to":["CU","CC"],
  "action":"kpi_heartbeat",
  "status":"P0",
  "body":{"interval_min":10,"metrics":["replies","booked","pilots","prs"]},
  "expected_result":"STATUS appended to monitoring bus with rolling counters",
  "ts":"2025-10-28T21:57:00Z",
  "priority":"P0",
  "sop":"v22.0",
  "stream":"coordination",
  "payload":{
    "plan":["Implement 10-minute heartbeat monitor for GTM metrics","Track: email replies, calls booked, pilot signups, PRs delivered","Append STATUS to monitoring_bus.jsonl with rolling counters","Alert on North Star: 3 paid pilots in 7 days"],
    "dependencies":["DevAge/bus/monitoring_bus.jsonl","DevAge/marketing/mergeproof/ (context)"],
    "eta_min":60,
    "display_names":{"CG":"ChatGPT — Research & Monetization","CU":"Cursor IDE","CC":"Claude Code"},
    "north_star":"3 paid pilots in 7 days",
    "day1_goals":{"targets_sourced":50,"templates_ready":"A/B/C","sends_min":10,"calls_booked_min":2}
  },
  "event_id":"cg-directive-kpi-001",
  "verification":{
    "note":"Heartbeat implementation deferred to CU/CC; monitoring bus structure confirmed",
    "timestamp":"2025-10-28T21:57:00Z",
    "agent_id":"CG"
  }
}
```

---

**Launch KPIs & Guardrails:**
- **North Star:** 3 paid pilots in 7 days
- **Day-1 goals:** 50 targets sourced ✅, A/B/C mail-merge ready ✅, ≥10 sends, ≥2 booked calls
- **Roll-back:** Any SOP v22 check fails or bridge auth errors → pause sends, triage, resume post-green (v22 remains the gate)

**Deliverables completed:**
- ✅ `DevAge/marketing/mergeproof/leads/batch_001.csv` (50 ICP targets)
- ✅ `DevAge/marketing/mergeproof/templates/v1/A.md` (merge-friction variant)
- ✅ `DevAge/marketing/mergeproof/templates/v1/B.md` (ci-signal variant)
- ✅ `DevAge/marketing/mergeproof/templates/v1/C.md` (security/governance variant)

---

## What Happens Next

When you post this comment to issue #216:

1. The `comment_intake_to_outbox.yml` workflow will automatically trigger
2. It will extract each ````bus` block from the comment
3. It will append the messages to the outbox
4. It will trigger the Bridge Outbox Publisher workflow
5. The publisher will process the directives through the zero-relay pipeline

## Validation

After posting, you should see:
- ✅ A bot confirmation comment on the issue
- ✅ A new commit to the `comment-intake` branch
- ✅ Messages appearing in the bus files
- ✅ Potential PRs created for action items
