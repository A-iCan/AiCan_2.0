# AiCan Metrics Directory

This directory contains metrics and observations for AiCan Dev Scientific Method experiments.

## Files

### `cg_e1_observations.jsonl`
JSONL log of observations from E1 (CG Research Blueprint) experiment.
Each line is a JSON object conforming to `e1_observation_schema.json`.

**Schema:** See `e1_observation_schema.json`

**Phases:**
1. **Baseline** (n=3): Research tasks WITHOUT blueprint template
2. **Experimental** (n=30): Research tasks WITH blueprint template

**Metrics Tracked:**
- **P2_time_to_insight_hours**: Time from DIRECTIVE to usable plan
- **G1_actionability_score**: 1-5 rating (4-5 = actionable)
- **G2_wtf_event**: Boolean indicating rollback/failure
- **G3_malformed_messages**: Count of schema validation failures

### `e1_observation_schema.json`
JSON Schema for E1 observation entries.
Validates structure of entries in `cg_e1_observations.jsonl`.

## Logging an Observation

### Manual Logging (Current)

1. Complete a research task (DIRECTIVE → STATUS)
2. Measure metrics:
   - P2: Calculate `(status_ts - directive_ts)` in hours
   - G1: Rate actionability 1-5 after reviewing output
   - G2: Mark true if response was wrong/useless/rolled back
   - G3: Run `tools/validate_bus_v3_1.py` to count malformed messages

3. Create entry:
```json
{
  "ts": "2025-11-16T18:00:00Z",
  "experiment_id": "E1-research-blueprint-v1",
  "correlation_id": "workflow-xyz",
  "directive_ts": "2025-11-16T16:00:00Z",
  "status_ts": "2025-11-16T17:30:00Z",
  "P2_time_to_insight_hours": 1.5,
  "G1_actionability_score": 4,
  "G1_rater": "user-001",
  "G2_wtf_event": false,
  "G3_malformed_messages": 0,
  "blueprint_used": true,
  "phase": "experimental",
  "notes": "Blueprint format helped structure options clearly",
  "pointers": ["DevAge/research/output-xyz.md"]
}
```

4. Append to `cg_e1_observations.jsonl` (one line per entry)

### Automated Logging (Future)

Create `tools/log_e1_observation.py` to:
- Parse bus JSONL for DIRECTIVE/STATUS pairs
- Calculate P2 automatically
- Prompt for G1/G2 ratings
- Validate and append to log

## Analysis

Once n≥30 observations collected:

1. **Baseline vs. Experimental Comparison**
   ```python
   # Example statistical test
   from scipy.stats import mannwhitneyu
   baseline_p2 = [obs["P2_time_to_insight_hours"] for obs in baseline_phase]
   experimental_p2 = [obs["P2_time_to_insight_hours"] for obs in experimental_phase]
   statistic, p_value = mannwhitneyu(baseline_p2, experimental_p2, alternative='less')
   print(f"P2 improvement: p={p_value:.4f}")
   ```

2. **Guardrail Checks**
   - G1: Count actionable (score ≥4) / total
   - G2: Count wtf_events / total
   - G3: Sum malformed_messages

3. **Decision (KIO Framework)**
   - If P2 improves ≥20% AND G1/G2/G3 within ±10% of baseline: **KEEP** (ship E1)
   - If marginal: **INTEGRATE** (adapt/test further)
   - If regresses: **OMIT** (rollback E1)

## References

- Experiment spec: `/experiments/active/E1-research-blueprint-v1.json`
- Experiments register: `/DevAge/notes/aican-dev-experiments.md`
- Adversarial analysis: `/docs/ADVERSARIAL_ANALYSIS_SCIENTIFIC_METHOD.md`
- Bus schema: `/aican/bus/schema_v3_1.py`

## Next Steps

1. ✅ Create schema and log files
2. ⏳ Collect baseline data (n=3, phase="baseline", blueprint_used=false)
3. ⏳ Activate E1 in CG orchestrator
4. ⏳ Collect experimental data (n=30, phase="experimental", blueprint_used=true)
5. ⏳ Run statistical analysis
6. ⏳ Make KIO decision
