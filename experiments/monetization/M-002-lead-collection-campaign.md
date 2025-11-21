# M-002: MergeProof Lead Collection Campaign

**Experiment ID:** M-002  
**Date:** 2025-11-21  
**Status:** READY

## Hypothesis

**H0:** MergeProof lead collection campaigns generate n>=30 qualified leads with telemetry validation  
**H1:** Top monetization experiments (WARM_EMAIL_PROOF, REFERRAL_LIGHTHOUSE, LINKEDIN_DMS_WARM) can collect sufficient leads for statistical validity

## Method

1. Execute top 3 monetization experiments from `EXPERIMENTS_MERGEPROOF.yaml`:
   - **WARM_EMAIL_PROOF** (status: running, EV: $1,521/hr, expected: 5 leads)
   - **REFERRAL_LIGHTHOUSE** (EV: $1,440/hr, expected: 2 leads)
   - **LINKEDIN_DMS_WARM** (EV: $832/hr, expected: 4 leads)
2. All leads flow through `/api/leads/mergeproof` endpoint
3. Telemetry validates: Each lead emits `LEAD_CREATED` event to `bus/events.jsonl`
4. Leads logged to `DevAge/monetization/_generated/leads.jsonl`
5. Collect n>=30 leads total (statistical validity threshold)

## Success Criteria

- **n >= 30:** Minimum sample size for statistical validity
- **Telemetry validation:** 100% of leads emit LEAD_CREATED events
- **Lead quality:** All leads from target channels (founder/CTO/engineering leads)
- **Conversion tracking:** Leads tracked through funnel (lead → call → deal)

## Results

- **n:** 0 (experiment not yet executed)
- **Telemetry validation:** Pending (will validate during execution)
- **Status:** Ready for execution

## Conclusion

**Status:** ⏳ **PENDING EXECUTION**

**Next Action:** Execute top 3 experiments, collect n>=30 leads, validate telemetry in production.

## Next Steps

1. **Execute WARM_EMAIL_PROOF** (2.0 hours, expected: 5 leads)
2. **Execute REFERRAL_LIGHTHOUSE** (1.0 hour, expected: 2 leads)
3. **Execute LINKEDIN_DMS_WARM** (1.5 hours, expected: 4 leads)
4. **Validate telemetry:** Verify all leads emit LEAD_CREATED events
5. **Update results:** Log metrics, calculate conversion rates
6. **Decision:** double_down | refine | kill based on data

