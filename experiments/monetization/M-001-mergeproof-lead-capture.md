# M-001: MergeProof Lead Capture Telemetry

**Experiment ID:** M-001  
**Date:** 2025-11-21  
**Status:** ACTIVE

## Hypothesis

**H0:** MergeProof lead capture telemetry emits valid CAP events to `bus/events.jsonl`  
**H1:** Telemetry wiring is functional and testable

## Method

1. Lead submitted via `/api/leads/mergeproof`
2. `bus.events_mergeproof_writer.emit_lead_created()` called
3. Event written to `bus/events.jsonl` with CAP envelope
4. Test validates: `tests/mergeproof/test_lead_bus_event.py`

## Results

- **pytest:** 1 passed ✅
- **Test validates:** CAP envelope structure, event_type, payload
- **Status:** Telemetry wiring functional

## Conclusion

**KEEP:** Telemetry implementation meets spec. Test passes, leads API wired.

## Next Steps

- Monitor production lead events
- Validate bus events in production logs
- Expand test coverage for edge cases

