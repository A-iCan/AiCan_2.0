# M-001: MergeProof Lead Capture Telemetry

**Experiment ID:** M-001  
**Date:** 2025-11-21  
**Status:** COMPLETE ✅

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
- **Real telemetry:** 4 events in `bus/events.jsonl` ✅
- **Status:** Telemetry wiring functional and validated

## Conclusion

**KEEP:** Telemetry implementation meets spec. Test passes, leads API wired, real events confirmed.

**Verdict:** ✅ **TELEMETRY VALIDATION COMPLETE** - Infrastructure ready for production lead collection.

## Next Steps

**P0 - Execute Lead Collection Campaign:**
1. Execute top monetization experiments from `EXPERIMENTS_MERGEPROOF.yaml`:
   - WARM_EMAIL_PROOF (status: running, EV: $1,521/hr)
   - REFERRAL_LIGHTHOUSE (EV: $1,440/hr)
   - LINKEDIN_DMS_WARM (EV: $832/hr)
2. Collect n>=30 leads through `/api/leads/mergeproof`
3. Validate telemetry in production logs (verify all leads emit LEAD_CREATED events)
4. Update experiment results with real metrics
5. Make "double_down | refine | kill" decision based on data

**P1 - Monitor Production Telemetry:**
- Validate bus events in production logs
- Expand test coverage for edge cases

