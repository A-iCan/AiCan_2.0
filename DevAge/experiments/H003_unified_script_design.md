# H003: Unified Validation Script

## Design
```python
#!/usr/bin/env python3
"""
Unified auto-merge validator
Modes: --dry-run (validation only) | --execute (actual merge)
"""
import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    
    if args.dry_run:
        # Validation mode
        prs = evaluate_all_prs()
        report_results(prs)
    elif args.execute:
        # Execution mode (same logic!)
        prs = evaluate_all_prs()  # <-- SAME FUNCTION
        merge_eligible_prs(prs)
```

## Benefits
- ✓ Zero logic divergence (same function for both modes)
- ✓ DRY principle (don't repeat yourself)
- ✓ Single source of truth

## Implementation Time
- 2 hours (merge existing scripts)

## Gates
- P0 Security: PASS (read-only in dry-run)
- P1 Performance: PASS (same speed as before)
- P2 Quality: PASS (reduces duplication = fewer bugs)

## Score Projection
- Value: HIGH (eliminates root cause of divergence)
- Cost: 2 hours  
- Reliability: HIGH (reduces complexity)
- Projected Score: 0.85 (KEEP)
