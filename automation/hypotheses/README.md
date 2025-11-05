# Hypothesis Queue

This directory contains the hypothesis queue for automated experiments.

## Files

- `queue.jsonl`: Active hypothesis queue (JSONL format, one hypothesis per line)
- `queue.jsonl.backup`: Backup of previous queue state

## Format

Each line in `queue.jsonl` is a JSON object with the following structure:

```json
{
  "id": "exp_001_01",
  "title": "Brief description of hypothesis",
  "file": "path/to/file.py",
  "hypothesis": "Detailed hypothesis statement",
  "change": "Description of proposed change",
  "test_cmd": "npm test",
  "expected_outcome": "P95 latency < 100ms",
  "baseline_metric": null,
  "status": "pending",
  "generated": "2025-11-05T08:00:00Z",
  "batch": 1
}
```

## Usage

### Generate hypotheses
```bash
python3 aican/agents/hypothesis_generator.py
```

### Check queue status
```bash
python3 aican/agents/hypothesis_generator.py --stats
```

### Clear queue
```bash
python3 aican/agents/hypothesis_generator.py --clear
```

## Integration with Jules

The hypothesis queue is consumed by Jules via `scripts/run_experiments.sh`:

```bash
./scripts/run_experiments.sh
```

Jules will:
1. Read hypotheses from `queue.jsonl`
2. Create experiment PRs (up to 300/day)
3. Auto-label PRs with `experiment` tag
4. Trigger statistical validation workflow
