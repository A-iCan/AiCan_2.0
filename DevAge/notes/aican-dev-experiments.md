# [A]iCan Dev Scientific Method – Experiments Register (v1)

The AiCan Dev Scientific Method treats every non-trivial change to CG/CU behavior as an explicit experiment:

- Generate many hypotheses.
- Test rapidly.
- Keep what works (measurably).
- Prune what doesn't.
- Maintain **0 regression** by enforcing guardrails.

This file is the canonical register of experiments.

---

## Metrics & Guardrails

### Primary Metrics (P)

- **P1_qualified_value**  
  Incremental qualified opportunity value that CG helps surface or influence per month.

- **P2_time_to_insight**  
  Median time from a `DIRECTIVE` with `role: "CG"` to a `STATUS` that contains a *usable* plan or decision.

### Guardrails (G)

- **G1_actionability**  
  Percentage of CG responses rated "actionable" (e.g., 4 or 5 on a 1–5 scale).

- **G2_wtf_events**  
  Number of responses per week that require rollback or are flagged as "wrong/useless".

- **G3_malformed_messages**  
  Number of v3 messages per week that fail schema validation.

### Zero-Regression Rule

An experiment can *ship* (become default behavior) only if:

- At least one primary metric (P1 or P2) improves or stays flat **AND**
- None of G1–G3 degrade beyond thresholds, e.g.:
  - G1_actionability: not worse than **-10%** vs baseline.
  - G2_wtf_events: no more than **+10%** vs baseline.
  - G3_malformed_messages: no more than **+10%** vs baseline.

If any guardrail crosses its threshold, the experiment must be rolled back or revised.

---

## Experiment E1 – CG Research Blueprint Template

**experiment_id:** `E1-research-blueprint-v1`  
**name:** CG Research Blueprint Template  
**owner:** `CG`  
**status:** `proposed` (initially)  
**roles impacted:** `CG` (Research & Monetization Lead), `CU` (Coordinator / User)

### Hypothesis

Standardizing CG responses for substantial research/monetization/architecture directives into a **Research Blueprint** will:

- Decrease **P2_time_to_insight** (faster path to usable plan).
- Increase **G1_actionability** (more consistently actionable responses).
- Keep **G3_malformed_messages** at or below baseline.

### Research Blueprint Template

For any substantial `DIRECTIVE` to `CG` with intent such as `cg.research.*` or `cg.monetization.*`, CG should respond with a structured blueprint containing:

1. **Problem & Constraints**
   - Clear restatement of the problem.
   - Known constraints (technical, time, resources, policies).

2. **External Landscape**
   - Concise review of relevant prior art, industry patterns, or R&D.
   - Citations / pointers as appropriate.

3. **Options (Tiered)**
   - 2–5 options ranked by complexity/ROI.
   - Tradeoffs, dependencies, and hidden risks.

4. **Experiments**
   - Concrete experiments (E1, E2, …).
   - For each: hypothesis, scope, metrics, guardrails, rough effort.

5. **Risks & Open Questions**
   - Explicit risk list.
   - Questions that must be answered before committing.

### Metrics for E1

- **Primary:**
  - `P2_time_to_insight` – measure qualitatively at first (self-reported / manually logged).
- **Guardrails:**
  - `G1_actionability` – subjective 1–5 rating per substantial response.
  - `G3_malformed_messages` – count of v3 validation failures per week.

### Success Criteria

E1 is considered successful if, over a reasonable window (e.g., several substantial directives):

- `P2_time_to_insight` improves by ~20% vs baseline estimates **OR** clearly feels faster and more consistent in practice.
- `G1_actionability` does not fall by more than 10% vs baseline.
- `G3_malformed_messages` does not increase by more than 10% vs baseline.

If an experiment fails these criteria, E1 behavior can be revised or rolled back.

---

## Future Experiments (Placeholders)

- **E2 – Monetization Radar**
  Scan repos/issues/notes on a schedule to propose monetization experiments, with strict guardrails to avoid idea spam.

- **E3 – Pattern Library**
  Maintain a small, growing library of AI/CRM design patterns that CG can reference in responses.
