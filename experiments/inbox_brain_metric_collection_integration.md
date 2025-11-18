# Inbox Brain Metric Collection Integration Design

**Date:** 2025-11-17
**Experiment:** H1 Inbox Brain Integration
**Status:** Design Phase

## Overview

This document describes how to integrate real-time metric collection from EmailMaintenanceEngine, EmailAgent, and GmailProductAgent into the Inbox Brain experiment framework.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Inbox Brain Experiment                   │
│                   (exp_inbox_brain_h1_integration.py)        │
└─────────────────────────────────────────────────────────────┘
                              │
                              ├─> InboxBrainMetricsCollector
                              │   - Collects per-email metrics
                              │   - Aggregates for evaluation
                              │   - Exports to dev_method.py
                              │
        ┌─────────────────────┴──────────────────────┐
        │                                            │
        ▼                                            ▼
┌──────────────────┐                    ┌──────────────────────┐
│ EmailMaintenance │                    │   EmailAgent +       │
│     Engine       │                    │ GmailProductAgent    │
│                  │                    │                      │
│ - IMAP polling   │<----- data ------->│ - Classification     │
│ - Categorization │                    │ - Security scan      │
│ - Priority calc  │                    │ - Response gen       │
│ - Database       │                    │ - ML style learning  │
└──────────────────┘                    └──────────────────────┘
        │                                            │
        └──────────── Metrics flow ─────────────────┘
                              │
                              ▼
                  ┌───────────────────────┐
                  │ EmailProcessingMetrics│
                  │                       │
                  │ - email_id            │
                  │ - category, priority  │
                  │ - action_taken        │
                  │ - action_was_useful   │
                  │ - latency_ms          │
                  │ - had_error           │
                  │ - security_incident   │
                  └───────────────────────┘
```

## Integration Points

### 1. EmailMaintenanceEngine Integration

**File:** `aican/email_maintenance_engine.py`

**Add metric collection hooks to:**

```python
# In process_email_maintenance() method (line 572)
def process_email_maintenance(self, email_data: Dict, account_type: str) -> Dict:
    start_time = time.time()

    # ... existing processing logic ...

    # NEW: Collect metrics if experiment is active
    if hasattr(self, 'metrics_collector') and self.metrics_collector:
        metrics = EmailProcessingMetrics(
            email_id=message_id,
            processed_at=datetime.now(),
            category=category.value,
            priority=priority.value,
            sentiment="neutral",  # TODO: Add sentiment analysis
            is_suspicious=is_suspicious,
            action_taken=", ".join(actions_taken),
            action_was_useful=False,  # TODO: Add feedback mechanism
            response_quality_score=0.0,  # TODO: Calculate if response generated
            style_match_score=0.0,
            latency_ms=(time.time() - start_time) * 1000,
            had_error=False,
            error_type=None,
            was_security_incident=is_suspicious and category == EmailCategory.SECURITY,
        )
        self.metrics_collector.record_email_processing(metrics)

    return processing_result
```

**Add experiment initialization:**

```python
# In __init__() method
def __init__(self, config_path: str = None, metrics_collector=None):
    # ... existing initialization ...
    self.metrics_collector = metrics_collector
```

### 2. EmailAgent Integration

**File:** `aican/agents/email_agent.py`

**Add metric collection to execute() method:**

```python
# In execute() method (line 116)
async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
    start_time = time.time()

    try:
        # ... existing execution logic ...

        # NEW: Collect metrics if experiment is active
        if hasattr(self, 'metrics_collector') and self.metrics_collector:
            metrics = EmailProcessingMetrics(
                email_id=task.get('email_data', {}).get('id', 'unknown'),
                processed_at=datetime.now(),
                category=analysis.category.value if 'analysis' in locals() else 'unknown',
                priority=analysis.priority.value if 'analysis' in locals() else 'unknown',
                sentiment=analysis.sentiment if 'analysis' in locals() else 'neutral',
                is_suspicious=analysis.risk_level == 'high' if 'analysis' in locals() else False,
                action_taken='analysis_complete',
                action_was_useful=True,  # TODO: Add feedback mechanism
                response_quality_score=analysis.confidence_score if 'analysis' in locals() else 0.0,
                style_match_score=0.0,
                latency_ms=(time.time() - start_time) * 1000,
                had_error=False,
                was_security_incident=False,
            )
            self.metrics_collector.record_email_processing(metrics)

        return result

    except Exception as e:
        # Record error metric
        if hasattr(self, 'metrics_collector') and self.metrics_collector:
            self.metrics_collector.record_email_processing(
                EmailProcessingMetrics(
                    email_id='error',
                    processed_at=datetime.now(),
                    category='error',
                    priority='unknown',
                    sentiment='neutral',
                    is_suspicious=False,
                    action_taken='error',
                    action_was_useful=False,
                    response_quality_score=0.0,
                    style_match_score=0.0,
                    latency_ms=(time.time() - start_time) * 1000,
                    had_error=True,
                    error_type=str(e),
                    was_security_incident=False,
                )
            )

        return {"success": False, "error": str(e), "agent_id": self.agent_id}
```

### 3. GmailProductAgent Integration

**File:** `aican/agents/gmail_product_agent.py`

**Add metric collection to process_email() method:**

```python
# In process_email() method (line 906)
async def process_email(self, email_data: Dict) -> EmailState:
    start_time = datetime.now()

    # ... existing processing logic ...

    # NEW: Collect metrics if experiment is active
    if hasattr(self, 'metrics_collector') and self.metrics_collector:
        from experiments.exp_inbox_brain_h1_integration import EmailProcessingMetrics

        metrics = EmailProcessingMetrics(
            email_id=result.message_id,
            processed_at=datetime.now(),
            category=result.category.value if result.category else 'unknown',
            priority=result.priority.value if result.priority else 'unknown',
            sentiment=result.sentiment or 'neutral',
            is_suspicious=result.is_suspicious,
            action_taken=result.action_taken or 'none',
            action_was_useful=False,  # TODO: Add feedback mechanism
            response_quality_score=result.confidence_score or 0.0,
            style_match_score=result.style_match_score or 0.0,
            latency_ms=result.processing_time_ms,
            had_error=False,
            was_security_incident=result.is_suspicious and result.category == 'security',
        )
        self.metrics_collector.record_email_processing(metrics)

    return result
```

## User Feedback Mechanism

To accurately measure `action_was_useful`, implement a feedback collection system:

### Option 1: Explicit Feedback (Recommended for Experiment)

```python
class UserFeedbackCollector:
    """Collect explicit user feedback on email actions"""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.setup_database()

    def setup_database(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS email_feedback (
                email_id TEXT PRIMARY KEY,
                action_taken TEXT,
                was_useful BOOLEAN,
                feedback_provided_at TIMESTAMP,
                feedback_note TEXT
            )
        """)
        conn.commit()
        conn.close()

    def request_feedback(self, email_id: str, action_taken: str):
        """Present feedback UI to user"""
        print(f"\n📧 Email {email_id}: Action '{action_taken}'")
        print("Was this action useful? (y/n): ", end="")
        # In production: use web UI, Gmail API labels, or notification

    def record_feedback(self, email_id: str, was_useful: bool, note: str = ""):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT OR REPLACE INTO email_feedback
            (email_id, was_useful, feedback_provided_at, feedback_note)
            VALUES (?, ?, ?, ?)
        """, (email_id, was_useful, datetime.now(), note))
        conn.commit()
        conn.close()
```

### Option 2: Implicit Feedback (Production)

Track implicit signals:
- Email marked as read within 5 minutes → likely useful
- Draft sent without modification → high quality
- Email archived immediately → successful categorization
- User manually changed label/category → incorrect classification

## Experiment Execution Steps

### Phase 1: Baseline Collection (Week 1)

```bash
# 1. Update EmailMaintenanceEngine with metric collection
# 2. Run baseline for 3-5 days, collect n≥150 emails

cd /home/user/AiCan_2.0
python3 -c "
from experiments.exp_inbox_brain_h1_integration import run_baseline_collection
metrics = run_baseline_collection(n_emails=150)
print(metrics)
"
```

### Phase 2: Variant Implementation (Week 2)

```bash
# 1. Implement unified Inbox Brain module (new file)
# 2. Integrate EmailAgent + EmailMaintenanceEngine + GmailProductAgent
# 3. Add metric collection to unified module
```

### Phase 3: Variant Collection (Week 3)

```bash
# Run variant for 3-5 days, collect n≥150 emails

python3 -c "
from experiments.exp_inbox_brain_h1_integration import run_variant_collection
metrics = run_variant_collection(n_emails=150)
print(metrics)
"
```

### Phase 4: Evaluation (Week 4)

```bash
# Evaluate experiment using dev_method.py framework

python3 experiments/exp_inbox_brain_h1_integration.py
```

### Phase 5: Decision (Week 4)

Based on ExperimentResult:
- **ACCEPTED** → Deploy Inbox Brain, deprecate separate flows
- **REJECTED** → Keep existing architecture, document learnings

## Next Implementation Tasks

1. **Add metrics_collector parameter to agent constructors** (1-2 hours)
   - EmailMaintenanceEngine.__init__()
   - EmailAgent.__init__()
   - GmailProductAgent.__init__()

2. **Implement metric collection hooks** (3-4 hours)
   - process_email_maintenance()
   - EmailAgent.execute()
   - GmailProductAgent.process_email()

3. **Create user feedback mechanism** (4-6 hours)
   - Database schema
   - Feedback collection UI
   - Integration with Gmail labels or notifications

4. **Run baseline collection** (3-5 days)
   - Process real emails through existing architecture
   - Collect minimum n=150 samples
   - Calculate baseline metrics

5. **Implement unified Inbox Brain module** (1-2 weeks)
   - Create new inbox_brain.py module
   - Integrate EmailAgent + EmailMaintenanceEngine + GmailProductAgent
   - Add shared intelligence layer
   - Add metric collection

6. **Run variant collection** (3-5 days)
   - Process real emails through unified Inbox Brain
   - Collect minimum n=150 samples
   - Calculate variant metrics

7. **Evaluate and decide** (1 day)
   - Run statistical tests
   - Apply dev_method.py evaluation
   - Make KEEP/INTEGRATE/OMIT decision

## Success Criteria

Experiment will be accepted (KEEP) if:

1. **Statistical validity:**
   - Total n ≥ 300 (baseline + variant)
   - p-value < 0.01
   - Cohen's d ≥ 0.20

2. **Metrics pass all constraints:**
   - useful_action_rate: variant ≥ baseline (no regression)
   - error_rate: variant ≤ baseline (no increase)
   - security_incidents: variant ≤ baseline (no increase)
   - latency_ms: variant ≤ baseline + 200ms (within tolerance)

3. **Guardrail tests pass:**
   - test_inbox_brain_email_analysis
   - test_inbox_brain_security_detection
   - test_inbox_brain_response_quality

4. **NNP score ≥ 0.70:**
   - Business value × Feasibility × Alignment / Risk ≥ 0.70

## References

- `aican/science/dev_method.py` - Core scientific method framework
- `aican/science/experiment_registry.py` - Experiment tracking
- `experiments/exp_inbox_brain_h1_integration.py` - H1 experiment implementation
- `CLAUDE.md § 3.4 CONTEXT Framework` - Anti-hallucination protocols
- `CLAUDE.md § 9.2 H0M + KIO Framework` - Decision methodology
