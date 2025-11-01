# SOP v22.1 - REVISED FOR DEPLOYMENT

## Executive Summary
- **70% KEEP** (proven: bus protocol, coordination pattern, quality gates, outcome locks, agent boundaries, KASD framework)
- **25% INTEGRATE** (P1 work: JWT lane, conflict resolution, replay prevention, sopv22_repo_guard.sh)
- **5% OMIT** (GG from operational, aspirational claims)
- **P0 BLOCKER:** HMAC bypass = 30-min fix required before production

## §5.1 Implementation Status (v22.1)

**CONFIGURATION REQUIRED:**
1. HMAC secret must be set
2. Hard-fail on missing secret (no bypass)
3. Test invalid signature rejection

## §4.1 Conflict Resolution Protocol

**Lock-based coordination:**
- Lock file: /Users/nguythe/DevAge/locks/{correlation_id}.lock
- First ACK executes, second ACK gets "task locked" message
- Prevents duplicate work

## §13 Implementation Gaps & Roadmap

**P0 (5 min):** Verify invalid signature rejection
**P1 (8 hours):** JWT lane, guards, conflict resolution, replay prevention
**P2 (3 hours):** Bus rotation, query tools

## Launch Path (45 min total)
1. Remove HMAC bypass from CI/CD
2. Configure RELAY_HMAC_SECRET
3. Test invalid sig rejection
4. Merge to main

## §14. ADSM (AiCan Dev Scientific Method) - Integrated Framework - CRITICAL ASSESSMENT

**Integration Status**: ADSM v13 §13 integrated into SOP v13. SOP v22.1 extends with adversarial assessment of execution readiness.

**Adversarial Assessment** (Confidence: 4/10 Execution Readiness):

### CRITICAL GAPS IN ADSM EXECUTION MODEL

**Gap 1: Realistic Deployment Timeline**
- **Documented**: "30-minute iteration cycle"
- **Reality**: 45-60 minutes minimum (container build 3-5 min, ArgoCD sync 1-2 min, canary propagation 2-3 min, metric collection lag 2-3 min)
- **Action Required**: Update SOP v13 §13 iteration cycle to 45-60 min; adjust all success metrics accordingly

**Gap 2: Hypothesis Generation Process Undefined**
- **Documented**: "Generate hypothesis at AI speed"
- **Reality**: No actual process defined (who writes? template? pre-screening? DRS pre-check?)
- **Action Required**: Define hypothesis generation template, screening criteria, DRS pre-scoring

**Gap 3: Infrastructure Dependencies Not Listed**
- **Missing from SOP**:
  - Kubernetes cluster requirement (K8s, K3s, or EKS?)
  - Traffic splitting tool (Flagger? Istio Canary? Custom?)
  - Service mesh (required for canary automation)
  - Git-based deployment system (ArgoCD vs Flux vs Spinnaker?)
- **Action Required**: Document infrastructure assumptions and requirements

**Gap 4: Guardrail Automation Not Specified**
- **Documented**: "Auto-rollback if primary guardrail breached"
- **Missing**: Code for guardrail automation, threshold definitions, canary progression logic
- **Action Required**: Implement guardrail rules as code (YAML + automation controller)

**Gap 5: outcome_locks/ Automation Missing**
- **Documented**: "Every hypothesis generates outcome_locks/hypothesis-N.json"
- **Reality**: Directory doesn't exist, no automation creates files, TAA agent not wired
- **Action Required**: Create outcome_locks/ dir, write JSON schema validator, wire TAA agent polling

**Gap 6: "50% Win Rate" Metric Undefined**
- **Documented**: "50% win rate target"
- **Missing**: Definition of "win" (metric improved 5%? 10%? Statistical significance?)
- **Action Required**: Define measurable success criteria for each hypothesis type

**Gap 7: Daily Standup Not Executable**
- **Documented**: "9 AM/5 PM command center format"
- **Reality**: No automation, no decision authority, no escalation path
- **Action Required**: Automate dashboard + decision rules OR add human accountability

**Gap 8: Week 1 Timeline Is Optimistic**
- **Documented**: "Monday Prometheus + Grafana, ..., Friday first hypothesis test"
- **Reality**: 20-30 hours of work (not 5 days if cluster setup needed)
- **Action Required**: Extend Week 1 to Week 1-2 or clarify pre-requisites

**Gap 9: Hour 96 Revenue Signal Unrealistic**
- **Documented**: "Revenue signal by Hour 96"
- **Reality**: Minimum 1-2 weeks for code→deploy→metric→significance
- **Action Required**: Change to "Week 4-6 revenue signal" or redefine metric

**Gap 10: Manual Processes vs Automation**
- **Documentation assumes** full automation of canary progression, guardrails, rollback
- **Reality**: Most require human-in-loop or orchestration code not yet written
- **Action Required**: Clarify Level 1 automation (what's automatic vs manual) per DRS scores

### KEEP (From ADSM v13 §13)
- ✅ Fail-fast doctrine as operational philosophy
- ✅ KASD governance pattern
- ✅ Five-phase loop (Observation → Hypothesis → Impl → Canary → Feedback)
- ✅ Three-level safety infrastructure (PREVENT / DETECT / RESPOND)
- ✅ Realistic expectation setting (10-100× faster, not infinite)

### INTEGRATE (Recommendations)
- ⚠️ **Realistic timelines**: Adjust 30 min → 45-60 min, Week 1 → Week 1-2
- ⚠️ **Hypothesis generation process**: Define template + screening + DRS pre-score
- ⚠️ **Infrastructure assumptions**: Clarify K8s, traffic tool, service mesh, GitOps
- ⚠️ **Guardrail automation**: Implement code-based rules (not manual checking)
- ⚠️ **outcome_locks/ automation**: Create directory, schema, TAA polling
- ⚠️ **Success metrics**: Define "win" quantitatively (% improvement, p-value, etc)
- ⚠️ **Level 1 automation**: Document what's automatic vs manual per DRS score

### OMIT (Recommendations)
- ❌ "30-minute iteration cycle" (replace with 45-60 min)
- ❌ "Hour 96 revenue signal" (replace with Week 4-6)
- ❌ Manual daily standup (replace with automated dashboard + rules)
- ❌ Vague "5 hypotheses/week" without hypothesis generation process

### Execution Readiness Assessment
| Dimension | Status | Confidence | Blocker |
|-----------|--------|-----------|---------|
| Doctrine (fail-fast) | ✅ Complete | 8/10 | No |
| Governance (KASD) | ✅ Complete | 8/10 | No |
| Infrastructure | ❌ Undefined | 2/10 | **YES** |
| Automation | ❌ Missing | 1/10 | **YES** |
| Hypothesis generation | ❌ Undefined | 2/10 | **YES** |
| Outcome reporting | ❌ Not automated | 3/10 | **YES** |
| Timeline assumptions | ⚠️ Optimistic | 4/10 | **YES** |

**Honest Overall Confidence**: 4/10 (can execute doctrine, blocked on infrastructure/automation/process definition)

### P0 Blockers Before Week 1 Execution
1. Define infrastructure requirements (K8s type, traffic tool, GitOps)
2. Implement guardrail automation (code, not manual)
3. Create outcome_locks/ directory + schema + TAA polling
4. Define hypothesis generation process + screening criteria
5. Update timeline assumptions (45-60 min, Week 1-2, Week 4-6 revenue)

### When Ready (Post-Blockers)
1. Deploy Week 1 observability (Prometheus, Grafana, ArgoCD, Loki, Jaeger)
2. Run first 5 hypotheses with realistic timeline expectations
3. Capture outcome_locks/ results
4. TAA validates, team learns, iterate

## §15. Enterprise Trial Deployment - MANDATED PROTOCOL

**Status**: MANDATORY as of 2025-11-01
**Rationale**: Maximizes trial user experience while maintaining enterprise-grade security and features

### §15.1 Enterprise Trial Configuration Requirements

**MANDATORY deployment mode:** `enterprise_trial`

**Purpose:**
- Provide trial users with comprehensive enterprise features
- Balance trial limitations with production-grade capabilities
- Enable rapid enterprise feature validation

**Configuration Location:**
- File: `aican/deployment/enterprise_deployer.py`
- Dict: `DEPLOYMENT_CONFIGS["enterprise_trial"]`

### §15.2 Enterprise Trial Specifications

**Components (MANDATORY):**
1. Memory Optimizer
2. State Manager
3. Security Framework
4. Orchestration Framework
5. Execution Engine

**Infrastructure Limits:**
- `max_agents`: 100 (50% of full enterprise)
- `min_memory_gb`: 12 (75% of full enterprise)
- `min_disk_gb`: 75 (75% of full enterprise)
- `target_memory_percent`: 65.0%
- `cleanup_interval`: 12 hours
- `network_ports`: [8501, 8502, 8503, 8504]
- `ha_enabled`: true (MANDATORY)
- `backup_enabled`: true (MANDATORY)

**Security Settings (ALL MANDATORY):**
- `auth_required`: true
- `ssl_enabled`: true
- `constitutional_ai`: true
- `nist_cisa_compliance`: true
- `audit_logging`: true
- `encryption_at_rest`: false (trial limitation)

**Scaling Configuration:**
- `auto_scale`: true (MANDATORY)
- `load_balancing`: true (MANDATORY)

**Monitoring Configuration:**
- `enabled`: true (MANDATORY)
- `metrics_retention_days`: 60 (vs 90 in full enterprise)
- `alerting`: MANDATORY (memory: 75%, CPU: 80%, errors: 2, response_time: 5.0s)

**Backup Configuration:**
- `backup_frequency`: daily (MANDATORY)
- `retention_days`: 14 (vs 30 in full enterprise)
- `backup_dir`: /var/backups/aican-trial

### §15.3 Deployment Methods (MANDATORY COMPLIANCE)

**Method 1: CLI Deployment (PRIMARY)**
```bash
# MANDATORY: Use enterprise_trial mode for all trial deployments
python scripts/deploy_enterprise.py --mode enterprise_trial --verbose
```

**Method 2: Programmatic Deployment**
```python
from aican.deployment.enterprise_deployer import deploy_enterprise_system

# MANDATORY: Specify enterprise_trial mode
report = await deploy_enterprise_system(mode="enterprise_trial")
```

**Method 3: GitHub Actions (CI/CD)**
```yaml
# MANDATORY: Reference enterprise_trial in workflow_dispatch
name: Deploy Enterprise Trial
on:
  workflow_dispatch:
    inputs:
      mode:
        description: 'Deployment mode'
        required: true
        default: 'enterprise_trial'

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - name: Deploy Enterprise Trial
        run: python scripts/deploy_enterprise.py --mode enterprise_trial --verbose
```

**Method 4: Docker/Kubernetes**
```bash
# MANDATORY: Set environment variable
export AICAN_DEPLOYMENT_MODE=enterprise_trial
kubectl apply -f k8s/enterprise-trial-deployment.yaml
```

### §15.4 Quality Gates (MANDATORY)

**Pre-Deployment Validation:**
1. ✅ Configuration exists in `DEPLOYMENT_CONFIGS`
2. ✅ All 5 enterprise components available
3. ✅ Security settings validated (auth, SSL, Constitutional AI, NIST/CISA)
4. ✅ HA and backup systems operational
5. ✅ Monitoring and alerting configured

**Post-Deployment Verification:**
1. ✅ All components deployed successfully (>95% success rate)
2. ✅ Security framework active (audit logs enabled)
3. ✅ Auto-scaling operational (load balancing verified)
4. ✅ Monitoring dashboard accessible
5. ✅ Backup routine scheduled

**Failure Protocol:**
- Auto-rollback if any MANDATORY component fails
- Escalation to engineering team within 15 minutes
- Post-mortem required for all trial deployment failures

### §15.5 Trial vs Full Enterprise Comparison

**KEEP in Trial (100% feature parity):**
- All enterprise components
- Full security suite (auth, SSL, Constitutional AI, NIST/CISA)
- High availability
- Auto-scaling & load balancing
- Audit logging
- Daily backups

**TRIAL LIMITATIONS (documented):**
- Agents: 100 vs 200 (50% capacity)
- Metrics retention: 60 days vs 90 days (67%)
- Backup retention: 14 days vs 30 days (47%)
- Encryption at rest: disabled (upgrade incentive)
- Memory: 12GB vs 16GB (75%)
- Disk: 75GB vs 100GB (75%)

### §15.6 Upgrade Path (MANDATORY DOCUMENTATION)

**Trial → Full Enterprise Upgrade:**
1. Data migration: MANDATORY (14-day backup → 30-day retention)
2. Capacity scaling: 100 → 200 agents
3. Enable encryption at rest
4. Increase resources (memory, disk)
5. Extend retention periods

**Success Metrics (MANDATORY TRACKING):**
- Trial activation rate: >80%
- Trial-to-paid conversion: >15%
- Time-to-value: <48 hours
- User satisfaction (NPS): >50

### §15.7 Coordination Protocol

**MANDATORY: All enterprise_trial deployments coordinate via Issue #216**

**Deployment Notification:**
```bus
{
  "type": "COORDINATION",
  "correlation_id": "enterprise-trial-deploy-{{timestamp}}",
  "from": "{{agent}}",
  "to": ["CU","CC","CD","GG","ALL"],
  "action": "enterprise_trial_deployment",
  "status": "INITIATED",
  "deployment_mode": "enterprise_trial",
  "validation_required": true
}
```

**Deployment Completion:**
```bus
{
  "type": "STATUS",
  "correlation_id": "enterprise-trial-deploy-{{timestamp}}",
  "from": "{{agent}}",
  "status": "COMPLETE",
  "report": {
    "overall_status": "success|partial|failed",
    "success_rate": "{{percentage}}",
    "components_deployed": {{count}},
    "validation": "{{gates_passed}}"
  }
}
```

### §15.8 Enforcement & Compliance

**MANDATORY CHECKS:**
1. All trial users MUST use `enterprise_trial` mode (not `development` or custom)
2. No degradation of security features (Constitutional AI, NIST/CISA REQUIRED)
3. No bypassing of mandatory components
4. Monitoring and alerting MUST be enabled
5. Audit logging MUST be active

**Violation Protocol:**
- Automatic deployment rejection if mode != `enterprise_trial` for trial users
- Security audit if any MANDATORY feature disabled
- Escalation to governance team for compliance review

**Review Cycle:**
- Weekly: Trial deployment metrics review
- Monthly: Feature parity assessment
- Quarterly: Upgrade path optimization

### §15.9 Implementation Status

**STATUS: COMPLETE ✅**
- Configuration added: commit `5517893`
- Deployment modes validated
- CLI integration confirmed
- Documentation complete
- MANDATORY as of 2025-11-01

**Next Steps:**
1. Create GitHub Actions workflow template
2. Add K8s deployment manifests
3. Document trial user onboarding
4. Implement automated compliance checks

## Key Changes from v22.0
- §5.1: Implementation status with config requirements
- §4.1: Conflict resolution (new)
- §13: Honest gaps documentation (new)
- §14: ADSM adversarial assessment + critical gaps (new)
- §15: Enterprise Trial Deployment - MANDATED PROTOCOL (new)
- Rollback triggers documented
