# Quick Start: Hypothesis Feedback Loop with Gemini Integration

## Setup (One-Time)

### 1. Set Gemini API Key (Optional but Recommended)

```bash
export GEMINI_API_KEY="your-api-key-here"
```

Or add to your `.bashrc` / `.zshrc`:

```bash
echo 'export GEMINI_API_KEY="your-api-key-here"' >> ~/.bashrc
source ~/.bashrc
```

**Note**: System works without API key using fallback mode.

### 2. Verify Installation

```bash
python3 -c "from automation.feedback.hypothesis_feedback_loop import HypothesisFeedbackLoop; print('✅ Ready')"
```

## Usage

### Standalone Feedback Loop

```python
from automation.feedback.hypothesis_feedback_loop import HypothesisFeedbackLoop

# Initialize
loop = HypothesisFeedbackLoop()

# Run feedback cycle
summary = loop.run_feedback_cycle()

# Check results
print(f"Outcomes: {summary['outcomes_collected']}")
print(f"Signals: {summary['signals_generated']}")
print(f"AI Learning: {summary.get('ai_learning_signal')}")
```

### Within Pipeline

```python
from automation.pipeline.hypothesis_execution_pipeline import HypothesisExecutionPipeline

# Initialize pipeline
pipeline = HypothesisExecutionPipeline()

# Run full cycle (includes feedback loop)
results = pipeline.execute_full_cycle()

# Stage 6 results
feedback_result = results['stages'][5]  # Stage 6 (0-indexed)
print(f"Feedback wired: {feedback_result.get('feedback_wired')}")
```

### Reading Feedback Signals

```python
import json

# Load learning signal
with open('automation/hypotheses/feedback_signal.json') as f:
    signal = json.load(f)

# Use in hypothesis generation
high_impact_files = signal['high_impact_files']
avoid_files = signal['avoid_files']
target_effect_size = signal['generation_strategy']['effect_size_target']
```

## Testing

### Run Test Suite

```bash
python3 automation/feedback/test_feedback_integration.py
```

### Quick Test

```python
from automation.feedback.test_feedback_integration import test_feedback_cycle

result = test_feedback_cycle()
print(f"Success: {result['success']}")
```

## Output Files

### Generated Files

| File | Purpose | Format |
|------|---------|--------|
| `automation/hypotheses/feedback_signal.json` | Learning signal for next generation | JSON |
| `automation/feedback/feedback_history.db` | Historical learning signals | SQLite |
| `automation/monitoring/hypothesis_metrics.db` | Hypothesis outcomes | SQLite |

### Example Feedback Signal

```json
{
  "status": "success",
  "key_insights": [
    "Focus on high-performing files",
    "Avoid systematic failures"
  ],
  "high_impact_files": ["file1.py"],
  "avoid_files": ["file2.py"],
  "generation_strategy": {
    "effect_size_target": 0.60,
    "focus_areas": ["area1"]
  },
  "confidence": 0.85
}
```

## Troubleshooting

### Issue: Gemini API Not Available

**Symptoms**: Logs show "using fallback"

**Solutions**:
1. Check API key: `echo $GEMINI_API_KEY`
2. Verify model availability: Try different models
3. Use fallback mode (fully functional)

### Issue: No Outcomes Collected

**Symptoms**: `outcomes_collected: 0`

**Solutions**:
1. Run hypothesis validation first (Stage 2)
2. Check metrics database exists
3. Adjust time window: `collect_outcomes(hours=48)`

### Issue: Database Not Found

**Symptoms**: SQLite errors

**Solutions**:
1. Databases auto-create on first run
2. Ensure write permissions: `chmod +w automation/`
3. Create directories: `mkdir -p automation/feedback`

## Configuration Options

### Initialize with Custom Settings

```python
loop = HypothesisFeedbackLoop(
    metrics_db="path/to/metrics.db",
    feedback_db="path/to/feedback.db",
    gemini_api_key="your-key"
)
```

### Adjust Time Window

```python
# Collect last 48 hours of outcomes
outcomes = loop.collect_outcomes(hours=48)

# Calculate weekly metrics for 14 days
metrics = loop.calculate_weekly_metrics(days=14)
```

## Integration with Hypothesis Generator

### Step 1: Generate Hypotheses

```python
from aican.agents.hypothesis_generator import HypothesisGenerator

generator = HypothesisGenerator(output_path="automation/hypotheses/queue.jsonl")
generator.generate_daily_hypotheses()
```

### Step 2: Validate Hypotheses

```python
from automation.pipeline.hypothesis_execution_pipeline import HypothesisExecutionPipeline

pipeline = HypothesisExecutionPipeline()
pipeline.stage_2_validate_hypotheses()
```

### Step 3: Run Feedback Loop

```python
feedback_result = pipeline.stage_6_feedback_and_learn()
```

### Step 4: Use Feedback in Next Generation

```python
import json

# Load feedback signal
with open('automation/hypotheses/feedback_signal.json') as f:
    feedback = json.load(f)

# Pass to generator
generator = HypothesisGenerator(learning_context=feedback)
generator.generate_daily_hypotheses()
```

## Performance Tips

### 1. Batch Processing

Process multiple cycles in batch for efficiency:

```python
for cycle in range(5):
    results = pipeline.execute_full_cycle()
    # Learning improves each cycle
```

### 2. Use Gemini API

Set API key for better learning signals:
- More nuanced insights
- Context-aware recommendations
- Better pattern detection

### 3. Increase Sample Size

More outcomes = better learning:

```python
# Collect more outcomes
outcomes = loop.collect_outcomes(hours=72)  # 3 days
```

## Monitoring

### Check Learning Progress

```python
# Get weekly metrics
metrics = loop.calculate_weekly_metrics(days=7)

print(f"Passage rate: {metrics['avg_passage_rate']:.1%}")
print(f"Effect size: {metrics['avg_effect_size']:.3f}")
print(f"Hypothesis count: {metrics['hypothesis_count']}")
```

### View Feedback History

```bash
sqlite3 automation/feedback/feedback_history.db "SELECT * FROM feedback_history ORDER BY created_at DESC LIMIT 10;"
```

## Next Steps

1. ✅ Phase 2e complete - Feedback loop integrated
2. ⏭️ Connect hypothesis generator to feedback signals
3. ⏭️ Run production cycle with real blackjack hypotheses
4. ⏭️ Monitor learning improvement over time
5. ⏭️ Optimize prompts based on real outcomes

## Support

**Documentation**: `/Users/nguythe/AiCan_2.0/automation/feedback/PHASE_2E_IMPLEMENTATION_SUMMARY.md`
**Tests**: `/Users/nguythe/AiCan_2.0/automation/feedback/test_feedback_integration.py`
**Source**: `/Users/nguythe/AiCan_2.0/automation/feedback/hypothesis_feedback_loop.py`

---

**Status**: ✅ Production Ready
**Version**: 1.0.0
**Last Updated**: 2025-11-05
