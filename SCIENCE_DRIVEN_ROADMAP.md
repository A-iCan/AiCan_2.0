# Science-Driven H61 Launch Roadmap
**Framework:** AiCan Dev Scientific Method (H0M + KIO)
**Date:** 2025-11-16
**Status:** POST-ADVERSARIAL ASSESSMENT

---

## PHASE 0: Foundation Fix (1-2 Days)

### 0.1 Create Scientific Notebook Database
**H0M Hypothesis:** "If we create episodic_memory.db with proper schema, TAA can analyze agent activities"

**Actions:**
```bash
# Create database structure
python3 << 'EOF'
import sqlite3
from pathlib import Path

db_path = Path('/Users/nguythe/AiCan_2.0/DevAge/aican/taa1/episodic_memory.db')
db_path.parent.mkdir(parents=True, exist_ok=True)

conn = sqlite3.connect(str(db_path))
cursor = conn.cursor()

# Activities table
cursor.execute("""
CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    agent_id TEXT NOT NULL,
    action_type TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    result TEXT,
    correlation_id TEXT UNIQUE,
    metadata TEXT
)
""")

# Metrics table
cursor.execute("""
CREATE TABLE IF NOT EXISTS metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    metric_name TEXT NOT NULL,
    metric_value REAL,
    agent_id TEXT,
    metadata TEXT
)
""")

# Create indices
cursor.execute("CREATE INDEX IF NOT EXISTS idx_agent_id ON activities(agent_id)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_correlation_id ON activities(correlation_id)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON activities(timestamp)")

conn.commit()
conn.close()
print("✅ Scientific Notebook database created")
EOF
```

**Measurement:** Database exists with schema, can write/read activities
**Decision:** KEEP (necessary infrastructure)

---

### 0.2 Build Real CRM Integration Layer
**H0M Hypothesis:** "If we connect SalesAgent to real CRM API, it can score real leads instead of mock data"

**Approach:**
1. Determine target CRM (ask user or default to stub variants)
2. Implement `crm_connector_api.py` with real Salesforce/HubSpot/Pipedrive
3. Wire real API credentials
4. Test with 10 real leads

**Expected Outcome:**
- SalesAgent scores real leads with real data
- Removes STUB mode dependency
- Enables realistic H61 testing

**Measurement:** 10 leads scored with real CRM data, scores reasonable
**Decision:** KEEP if scores align with business rules, INTEGRATE if tweaks needed

---

### 0.3 Build Real ProductCatalog Integration
**H0M Hypothesis:** "If we connect ProductAgent to real product database, it can match real products instead of mock data"

**Approach:**
1. Determine product data source (database, API, spreadsheet)
2. Implement real ProductCatalog connector
3. Wire data source credentials
4. Test with 10 products and 10 leads

**Expected Outcome:**
- ProductAgent matches real products to real leads
- Removes STUB mode dependency
- Enables realistic recommendations

**Measurement:** 10 leads get real product recommendations with valid match scores
**Decision:** KEEP if recommendations sensible, INTEGRATE if matching logic needs tuning

---

## PHASE 1: Build TAA Infrastructure (2-3 Days)

### 1.1 Implement TAA Agent Classes
**H0M Hypothesis:** "If we build TAA1st, TAA1sc, TAA1co agents with proper H0M framework, they can autonomously analyze and improve agents"

**What to Build:**

**TAA1st (Statistician):**
```python
class TAA1stAgent:
    """Statistical analysis of agent behavior patterns"""

    def analyze_agent_performance(self, agent_id: str, time_window_hours: int = 24):
        """Query Scientific Notebook for activities, compute statistics"""
        # Read activities from episodic_memory.db
        # Calculate: success_rate, avg_score, anomalies
        # Return: PatternAnalysis object
        pass

    def detect_anomalies(self, agent_id: str):
        """Find unusual patterns using Isolation Forest"""
        pass

    def test_hypothesis(self, hypothesis: str, null_hypothesis: str):
        """Run t-test, chi-square, ANOVA on activity data"""
        # p < 0.05 for statistical significance
        pass
```

**TAA1sc (Scientist):**
```python
class TAA1scAgent:
    """Validates hypotheses using H0M + KIO framework"""

    def validate_hypothesis(self, hypothesis: Hypothesis) -> ValidationResult:
        """
        H0M Validation:
        1. Hypothesis: "If X changes, Y improves"
        2. Outcome: Measure specific improvement metric
        3. Measurement: n >= 30 samples, track baseline vs. new
        4. Gate: p < 0.05 statistical significance
        """
        pass

    def compute_kio_score(self, result: ValidationResult) -> KIOScore:
        """
        KEEP (NNP >= 0.70): Deploy system-wide
        INTEGRATE (NNP 0.40-0.69): Adapt and test
        OMIT (NNP < 0.40): Archive
        """
        pass
```

**TAA1co (Code Agent):**
```python
class TAA1coAgent:
    """Proactive code improvement recommendations"""

    def analyze_code_patterns(self, agent_id: str):
        """Find repeated patterns, suggest improvements"""
        pass

    def generate_improvement_pr(self, improvement: Improvement):
        """Create PR with NNP score and justification"""
        pass
```

**Measurement:** All 3 TAA agents implement H0M + KIO framework correctly
**Decision:** KEEP (core meta-learning infrastructure)

---

### 1.2 Wire TAA Autonomous Loop
**H0M Hypothesis:** "If TAA agents wake up every 60 seconds and analyze activities, they can generate improvement PRs with KIO scores"

**Implementation:**
```python
class TAA1FeedbackLoop:
    """Autonomous improvement cycle every 60 seconds"""

    async def run_cycle(self):
        # Step 1: Read new activities from Scientific Notebook
        activities = self.notebook.get_activities(since=self.last_check)

        # Step 2: Analyze patterns (TAA1st)
        patterns = self.statistician.analyze(activities)

        # Step 3: Generate hypotheses
        hypotheses = self.generate_hypotheses(patterns)

        # Step 4: Validate with science (TAA1sc)
        validated = self.scientist.validate(hypotheses)

        # Step 5: Generate PRs (TAA1co)
        for validation in validated:
            if validation.kio_score >= 0.70:  # KEEP threshold
                self.code_agent.generate_pr(validation)

                # Step 6: Request approval from MasterOrchestratorTu
                approval = await self.orchestrator.approve_improvement(validation)
                if approval.approved:
                    # Auto-merge and deploy
                    self.github.merge_pr(validation.pr_number)
```

**Measurement:** Loop executes every 60s, generates ≥1 PR/day with valid KIO scores
**Decision:** KEEP if PRs improve system, INTEGRATE if false positives, OMIT if no improvements found

---

## PHASE 2: Wire H61 Workflow (1-2 Days)

### 2.1 Create H61 Orchestrator
**H0M Hypothesis:** "If we create an orchestrator that sequences Score → Recommend → Email → Log → Gate, H61 workflow executes end-to-end"

**Implementation:**
```python
class H61Orchestrator:
    """Lead scoring → product recommendation → email → persistence → statistical gate"""

    async def execute_h61_workflow(self, lead: Dict) -> H61Result:
        correlation_id = uuid.uuid4()

        try:
            # Phase 1: Score the lead
            lead_score = await self.sales_agent.score_lead(lead)
            self.log_activity(correlation_id, "score_lead", lead_score)

            if lead_score.score < 50:  # Reject threshold
                return H61Result(status="rejected", score=lead_score.score)

            # Phase 2: Recommend products
            recommendations = await self.product_agent.recommend_product(lead)
            self.log_activity(correlation_id, "recommend_products", recommendations)

            # Phase 3: Compose and send email
            email_draft = await self.gmail_agent.draft_email(lead, recommendations[0])
            email_result = await self.gmail_agent.send_email(email_draft)
            self.log_activity(correlation_id, "send_email", email_result)

            # Phase 4: Persist to Notion
            notion_result = await self.notion_agent.create_deal_record(lead, recommendations[0], email_result)
            self.log_activity(correlation_id, "persist_notion", notion_result)

            # Phase 5: Statistical gate (H63)
            gate_decision = await self.h63_gate.evaluate(lead_score, email_result)
            self.log_activity(correlation_id, "h63_gate", gate_decision)

            return H61Result(
                status="success",
                score=lead_score.score,
                recommendation=recommendations[0],
                email_sent=True,
                gate_decision=gate_decision,
                correlation_id=correlation_id
            )

        except Exception as e:
            self.log_activity(correlation_id, "error", str(e))
            raise

    def log_activity(self, correlation_id: str, action_type: str, result: Any):
        """Write to Scientific Notebook for TAA analysis"""
        self.notebook.log_activity(
            agent_id="H61",
            action_type=action_type,
            status="success" if result else "failed",
            result=json.dumps(result, default=str),
            correlation_id=correlation_id
        )
```

**Measurement:** Workflow executes 100% end-to-end, all phases complete, correlation IDs tracked
**Decision:** KEEP (core workflow logic)

---

### 2.2 Build H62 Persistence Layer
**H0M Hypothesis:** "If we persist H61 results to Notion with full schema, data integrity is maintained for analysis"

**Schema:**
```
Deals Database:
- lead_id (unique)
- lead_name
- company
- lead_score (0-100)
- recommendation (product name)
- match_score (0-1.0)
- email_sent (boolean)
- email_open_rate (after tracking)
- decision (KEEP/INTEGRATE/OMIT)
- created_at
- updated_at
- correlation_id (for tracing)
```

**Implementation:**
```python
class H62PersistenceLayer:
    async def persist_h61_result(self, result: H61Result):
        # Create or update deal record in Notion
        deal_record = {
            "Lead Name": result.lead.name,
            "Company": result.lead.company,
            "Lead Score": result.score,
            "Recommendation": result.recommendation.product_name,
            "Match Score": result.recommendation.match_score,
            "Email Sent": result.email_sent,
            "Gate Decision": result.gate_decision.decision,
            "Correlation ID": result.correlation_id,
            "Status": result.status
        }

        await self.notion_agent.create_or_update_deal(deal_record)

        # Also create activity log entry
        await self.notebook.log_activity(
            agent_id="H62",
            action_type="persist_result",
            status="success",
            result=json.dumps(deal_record),
            correlation_id=result.correlation_id
        )
```

**Measurement:** 100% of H61 results persisted, data schema validated, retrievable for analysis
**Decision:** KEEP (required for auditability)

---

### 2.3 Build H63 Statistical Gate
**H0M Hypothesis:** "If we evaluate H61 performance using statistical significance tests, we can KEEP/INTEGRATE/OMIT with confidence"

**Gate Logic:**
```python
class H63StatisticalGate:
    """Decision gate based on measured performance"""

    async def evaluate(self, lead_score: LeadScore, email_result: EmailResult) -> GateDecision:
        """
        H0M Evaluation:
        - Hypothesis: "H61 process improves lead conversion"
        - Outcome: Measure email open rate, response rate
        - Measurement: Compare H61 results vs. baseline (n >= 30)
        - Gate: p < 0.05 significance threshold
        """

        # Get H61 performance data
        h61_data = await self.notebook.get_activities(agent_id="H61", days=7)

        # Calculate conversion metrics
        opens = sum(1 for a in h61_data if a.email_open == True)
        responses = sum(1 for a in h61_data if a.response_received == True)
        total = len(h61_data)

        if total < 30:
            return GateDecision(decision="DEFER", reason="Insufficient samples (n < 30)")

        # Run statistical test
        baseline_open_rate = 0.20  # 20% expected
        observed_open_rate = opens / total

        t_stat, p_value = scipy.stats.ttest_1samp(
            [1 if a.email_open else 0 for a in h61_data],
            baseline_open_rate
        )

        if p_value < 0.05:  # Statistically significant
            if observed_open_rate > baseline_open_rate:
                return GateDecision(decision="KEEP", reason=f"H61 improves open rate: {observed_open_rate:.1%} vs {baseline_open_rate:.1%} (p={p_value:.4f})")
            else:
                return GateDecision(decision="OMIT", reason=f"H61 decreases open rate (p={p_value:.4f})")
        else:
            return GateDecision(decision="INTEGRATE", reason=f"Difference not significant (p={p_value:.4f}), needs tuning")
```

**Measurement:** Gate makes KEEP/INTEGRATE/OMIT decisions with p < 0.05 statistical significance
**Decision:** KEEP (rigorous decision framework)

---

## PHASE 3: Testing (2-3 Days)

### 3.1 Create E2E Test Suite
**H0M Hypothesis:** "If we create pytest tests with 30+ real-world scenarios, H61 is regression-protected"

**Test Structure:**
```python
class TestH61EndToEnd:
    """Comprehensive H61 workflow testing"""

    async def test_h61_high_value_lead(self):
        """Lead that should score high (70+) and get recommendation"""
        lead = {
            "id": "test-high-001",
            "name": "Acme Corp",
            "company": "Acme",
            "value": 100000,
            "interest": "high interest interaction recent"
        }

        result = await self.h61_orchestrator.execute_h61_workflow(lead)

        assert result.status == "success"
        assert result.score >= 70
        assert len(result.recommendation) > 0
        assert result.email_sent == True
        assert result.gate_decision.decision in ["KEEP", "INTEGRATE", "OMIT"]

    async def test_h61_low_value_lead(self):
        """Lead that should score low (<50) and get rejected"""
        lead = {
            "id": "test-low-001",
            "name": "Small Startup",
            "value": 5000,
            "interest": "maybe interested"
        }

        result = await self.h61_orchestrator.execute_h61_workflow(lead)

        assert result.status == "rejected"
        assert result.score < 50

    async def test_h61_correlation_tracking(self):
        """Verify correlation IDs track activities end-to-end"""
        lead = {...}
        result = await self.h61_orchestrator.execute_h61_workflow(lead)

        activities = await self.notebook.get_activities(
            correlation_id=result.correlation_id
        )

        assert len(activities) >= 5  # score, recommend, email, persist, gate
        assert all(a.correlation_id == result.correlation_id for a in activities)

    async def test_h61_data_integrity(self):
        """Verify data persisted correctly to Notion"""
        lead = {...}
        result = await self.h61_orchestrator.execute_h61_workflow(lead)

        notion_record = await self.notion_agent.get_deal(result.correlation_id)

        assert notion_record.lead_score == result.score
        assert notion_record.email_sent == result.email_sent
        assert notion_record.correlation_id == result.correlation_id
```

**Target:** 30+ tests covering:
- Happy path (high-value leads)
- Rejection path (low-value leads)
- Error handling (API failures)
- Data integrity (Notion persistence)
- Correlation tracking
- TAA data logging

**Measurement:** All 30+ tests pass, coverage >= 80%
**Decision:** KEEP (regression protection)

---

## PHASE 4: Production Hardening (0.5-1 Day)

### 4.1 Add Monitoring & Alerting
- Prometheus metrics for H61 workflow latency, success rate
- Grafana dashboards for real-time monitoring
- Slack alerts for errors
- SLA tracking (P95 latency < 5s, error rate < 1%)

### 4.2 Add Retry Logic & Circuit Breakers
- Exponential backoff for API failures
- Circuit breaker pattern for dependent services
- Dead-letter queue for failed processes

### 4.3 Security Hardening
- Credential management via TuAgent security layer
- Rate limiting on CRM/Gmail/Notion APIs
- Audit logging for compliance

---

## Success Criteria by Phase

| Phase | Deliverable | Success Metric | Status |
|-------|-------------|-----------------|--------|
| 0 | Scientific Notebook + Real CRM/Product integration | Agents work with real data | ⏳ TODO |
| 1 | TAA agent infrastructure | 60s autonomous cycles, KIO scores | ⏳ TODO |
| 2 | H61/H62/H63 workflows | E2E workflow executes | ⏳ TODO |
| 3 | Test suite | 30+ tests pass, coverage >= 80% | ⏳ TODO |
| 4 | Production ready | P95 < 5s, error rate < 1% | ⏳ TODO |

---

## Timeline

- **Week 1:**
  - Phase 0: Foundation (1-2 days)
  - Phase 1: TAA infrastructure (2-3 days)

- **Week 2:**
  - Phase 2: H61/H62/H63 workflows (1-2 days)
  - Phase 3: Testing (2-3 days)
  - Phase 4: Hardening (0.5-1 day)

**Total: 9-12 days (~2 weeks) to production**

---

## Decision Framework (KIO)

**KEEP (Deploy system-wide):**
- ✅ All 30+ tests pass
- ✅ P95 latency < 5s
- ✅ Error rate < 1%
- ✅ H63 statistical gate: p < 0.05
- ✅ NNP score >= 0.70

**INTEGRATE (Adapt and test):**
- ⚠️ Some tests fail (< 10%)
- ⚠️ P95 latency 5-10s
- ⚠️ Error rate 1-5%
- ⚠️ H63 gate: p > 0.05 (not significant)
- ⚠️ NNP score 0.40-0.69

**OMIT (Archive):**
- ❌ > 10% tests fail
- ❌ P95 latency > 10s
- ❌ Error rate > 5%
- ❌ H63 gate: negative correlation (makes things worse)
- ❌ NNP score < 0.40

---

**Framework:** H0M (Hypothesis-Outcome-Measurement) + KIO (Keep/Integrate/Omit)
**Status:** POST-ADVERSARIAL ASSESSMENT - Ready to proceed with rigorous science-driven execution

