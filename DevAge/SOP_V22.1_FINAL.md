# SOP v22.1 - REVISED FOR DEPLOYMENT

## Executive Summary
- **70% KEEP** (proven: bus protocol, coordination pattern, quality gates, outcome locks, agent boundaries, KASD framework)
- **25% INTEGRATE** (P1 work: JWT lane, conflict resolution, replay prevention, sopv22_repo_guard.sh)
- **5% OMIT** (GG from operational, aspirational claims)
- **P0 BLOCKER:** HMAC bypass = 30-min fix required before production

## §5.1 Implementation Status (v22.1)

**CONFIGURATION REQUIRED:**
1. HMAC secret must be set
2. Hard-fail on missing secret (no bypass)
3. Test invalid signature rejection

## §4.1 Conflict Resolution Protocol

**Lock-based coordination:**
- Lock file: /Users/nguythe/DevAge/locks/{correlation_id}.lock
- First ACK executes, second ACK gets "task locked" message
- Prevents duplicate work

## §13 Implementation Gaps & Roadmap

**P0 (5 min):** Verify invalid signature rejection
**P1 (8 hours):** JWT lane, guards, conflict resolution, replay prevention
**P2 (3 hours):** Bus rotation, query tools

## Launch Path (45 min total)
1. Remove HMAC bypass from CI/CD
2. Configure RELAY_HMAC_SECRET
3. Test invalid sig rejection
4. Merge to main

## Key Changes from v22.0
- §5.1: Implementation status with config requirements
- §4.1: Conflict resolution (new)
- §13: Honest gaps documentation (new)
- Rollback triggers documented
