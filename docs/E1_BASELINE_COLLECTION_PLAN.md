# E1 Baseline Collection Plan

**Experiment:** E1-research-blueprint-v1 (CG Research Blueprint Template)
**Status:** baseline_collection
**Phase:** Baseline (n=3 tasks WITHOUT blueprint)
**Updated:** 2025-11-16

---

## Objective

Collect baseline measurements for E1 experiment by observing CG performance on research directives **WITHOUT** using the Research Blueprint template.

**Why baseline first?**
- Establishes natural variance in metrics
- Provides comparison point for experimental phase
- Prevents confirmation bias (measuring improvement requires baseline)
- Enables statistical significance testing

---

## Baseline Requirements

### Sample Size
- **n = 3** research tasks
- Must be substantial research directives (>100 words)
- Representative of typical CG research workload

### Conditions
- ❌ **Blueprint template NOT used**
- ✅ CG responds naturally (without structured template)
- ✅ Same metrics measured as experimental phase
- ✅ Same task complexity as experimental phase

### Task Selection Criteria
Tasks must:
1. Be research-oriented (not tactical questions)
2. Require external landscape analysis
3. Involve evaluating multiple options
4. Benefit from structured thinking
5. Have clear success criteria

**Examples of suitable tasks:**
- "Research best practices for multi-agent coordination in production systems"
- "Analyze monetization opportunities in the current codebase"
- "Evaluate architectural patterns for event-driven workflows"

**Examples of unsuitable tasks:**
- "What does this error mean?" (too tactical)
- "Fix this bug" (not research)
- "List all Python files" (too simple)

---

## Metrics to Collect

For each of the 3 baseline tasks, measure:

### P2_time_to_insight (Primary Metric)
**Definition:** Hours from DIRECTIVE to STATUS with usable plan

**Measurement:**
1. Record `directive_ts` when task is posted to CG
2. Record `status_ts` when CG responds with research output
3. Calculate: `(status_ts - directive_ts)` in hours
4. Extract from bus JSONL: correlation_id links DIRECTIVE to STATUS

**Success criteria:** Actionable output received (not just acknowledgment)

---

### G1_actionability (Guardrail)
**Definition:** Subjective rating of response actionability (1-5 scale)

**Measurement:**
1. After reviewing CG's response, rate actionability:
   - 5: Highly actionable (clear next steps, well-structured, ready to execute)
   - 4: Actionable (mostly clear, minor gaps)
   - 3: Somewhat actionable (requires clarification)
   - 2: Poorly actionable (vague, lacks specifics)
   - 1: Not actionable (useless, wrong, or confusing)

2. **Two independent raters** score each response
3. Resolve disagreements via discussion (consensus rating)
4. Track inter-rater reliability (Fleiss' Kappa)

**Threshold:** Score ≥4 = "actionable"

---

### G2_wtf_events (Guardrail)
**Definition:** Boolean flag for responses requiring rollback or flagged wrong/useless

**Measurement:**
- `true`: Response caused confusion, was rolled back, or required major rework
- `false`: Response was acceptable (even if not perfect)

**Reason codes (if true):**
- `hallucination`: CG made up information
- `wrong_context`: CG misunderstood the task
- `incomplete`: CG stopped mid-response
- `off_topic`: CG answered wrong question
- `other`: Describe in notes

---

### G3_malformed_messages (Guardrail)
**Definition:** Count of bus messages failing v3.1 schema validation

**Measurement:**
1. After task completes, extract all messages with same correlation_id
2. Run validator:
   ```bash
   python tools/validate_bus_v3_1.py DevAge/bus/outbox/bus_outbox.jsonl
   ```
3. Count validation failures for this correlation_id
4. Log count in observation

**Target:** 0 malformed messages

---

## Data Collection Procedure

### Step 1: Prepare Task
1. Select a research task meeting criteria (see above)
2. Formulate as a clear DIRECTIVE
3. Post to CG via bus (or appropriate interface)
4. Record `correlation_id` and `directive_ts`

### Step 2: Wait for Response
1. CG processes task naturally (NO blueprint template)
2. CG posts STATUS with research output
3. Record `status_ts`

### Step 3: Measure Metrics
1. Calculate P2: `(status_ts - directive_ts)` in hours
2. Review output and rate G1 (two raters)
3. Flag G2 if response caused issues
4. Run validator for G3

### Step 4: Log Observation
Create observation entry in `/metrics/cg_e1_observations.jsonl`:

```json
{
  "ts": "2025-11-16T20:00:00Z",
  "experiment_id": "E1-research-blueprint-v1",
  "correlation_id": "baseline-task-1",
  "directive_ts": "2025-11-16T18:00:00Z",
  "status_ts": "2025-11-16T19:30:00Z",
  "P2_time_to_insight_hours": 1.5,
  "G1_actionability_score": 3,
  "G1_rater": "user-001",
  "G2_wtf_event": false,
  "G3_malformed_messages": 0,
  "blueprint_used": false,
  "phase": "baseline",
  "notes": "Response was okay but lacked structure. Hard to extract specific next steps.",
  "pointers": ["DevAge/research/baseline-task-1-output.md"]
}
```

### Step 5: Repeat for n=3
Complete 3 baseline tasks before moving to experimental phase.

---

## Baseline Analysis

After collecting 3 observations:

### Compute Baseline Statistics

```python
import json

# Load observations
baseline_obs = []
with open("metrics/cg_e1_observations.jsonl") as f:
    for line in f:
        obs = json.loads(line)
        if obs["phase"] == "baseline":
            baseline_obs.append(obs)

# P2: Time to insight
p2_values = [obs["P2_time_to_insight_hours"] for obs in baseline_obs]
p2_median = sorted(p2_values)[len(p2_values)//2]
p2_mean = sum(p2_values) / len(p2_values)
print(f"P2 baseline: median={p2_median:.2f}h, mean={p2_mean:.2f}h")

# G1: Actionability
g1_scores = [obs["G1_actionability_score"] for obs in baseline_obs]
g1_actionable = sum(1 for s in g1_scores if s >= 4)
g1_rate = g1_actionable / len(g1_scores)
print(f"G1 baseline: {g1_actionable}/{len(g1_scores)} actionable ({g1_rate*100:.1f}%)")

# G2: WTF events
g2_events = sum(1 for obs in baseline_obs if obs["G2_wtf_event"])
g2_rate = g2_events / len(baseline_obs)
print(f"G2 baseline: {g2_events}/{len(baseline_obs)} wtf events ({g2_rate*100:.1f}%)")

# G3: Malformed messages
g3_total = sum(obs["G3_malformed_messages"] for obs in baseline_obs)
print(f"G3 baseline: {g3_total} total malformed messages")
```

### Update E1 Experiment JSON

Edit `/experiments/active/E1-research-blueprint-v1.json`:

```json
"success_criteria": {
  "P2_time_to_insight": {
    "baseline_value": 2.3,  // <-- INSERT median from analysis
    ...
  },
  "G1_actionability": {
    "baseline_value": 0.67,  // <-- INSERT rate from analysis (67%)
    ...
  },
  ...
}
```

---

## Transition to Experimental Phase

Once baseline complete:

1. ✅ Update experiment status: `"baseline_collection"` → `"running"`
2. ✅ Update phase status in JSON:
   ```json
   "phases": {
     "baseline": {
       "status": "completed",
       "completed_observations": 3
     },
     "experimental": {
       "status": "running",
       "completed_observations": 0
     }
   }
   ```
3. ✅ **Activate blueprint template** in CG orchestrator
4. ✅ Begin experimental phase (n=30 tasks WITH blueprint)

---

## Success Criteria for Baseline Phase

Baseline phase is complete when:
- [x] 3 observations logged in `cg_e1_observations.jsonl`
- [x] All observations have `phase: "baseline"` and `blueprint_used: false`
- [x] Baseline statistics calculated and documented
- [x] E1 experiment JSON updated with baseline values
- [x] Inter-rater reliability ≥0.6 (for G1 ratings)

---

## Common Pitfalls to Avoid

### ❌ DON'T:
1. **Use blueprint during baseline** - Invalidates comparison
2. **Cherry-pick easy tasks** - Biases baseline low
3. **Skip rating steps** - Need full metrics for all 3 tasks
4. **Use same rater for all G1 ratings** - Introduces bias
5. **Rush through tasks** - Quality > speed for experiment validity

### ✅ DO:
1. **Keep tasks comparable** - Similar complexity for baseline and experimental
2. **Log observations immediately** - Don't rely on memory
3. **Document edge cases** - Use notes field liberally
4. **Save output artifacts** - Use pointers to preserve evidence
5. **Calculate statistics** - Don't eyeball baseline values

---

## Timeline

**Estimated duration:** 3-5 days (depends on task complexity and CG availability)

**Milestones:**
- Day 1: Select 3 baseline tasks, complete task 1
- Day 2-3: Complete tasks 2-3
- Day 4: Analyze baseline data, update E1 JSON
- Day 5: Transition to experimental phase

---

## References

- Experiment spec: `/experiments/active/E1-research-blueprint-v1.json`
- Observations log: `/metrics/cg_e1_observations.jsonl`
- Observation schema: `/metrics/e1_observation_schema.json`
- Validator tool: `/tools/validate_bus_v3_1.py`
- Metrics README: `/metrics/README.md`
- Adversarial analysis: `/docs/ADVERSARIAL_ANALYSIS_SCIENTIFIC_METHOD.md`

---

## Questions?

**Q: Why only n=3 for baseline?**
A: Statistical power comes from the experimental phase (n=30). Baseline establishes reference point; 3 is sufficient to estimate central tendency and variance.

**Q: What if baseline shows blueprint is WORSE?**
A: That's a valid outcome! If experimental phase shows regression, we OMIT (rollback E1 per zero-regression rule).

**Q: Can I use historical data as baseline?**
A: No. Must collect fresh data to ensure same conditions (models, prompts, task types) as experimental phase.

**Q: What if CG accidentally uses blueprint during baseline?**
A: Discard that observation and redo. Mark as `invalid` in notes but keep for audit trail.

---

**Status:** Ready to begin baseline collection
**Next action:** Select first baseline task and post DIRECTIVE to CG
