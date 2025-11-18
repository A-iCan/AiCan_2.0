# Actionable Summary — Environment & Test Readiness (18 Nov 2025)

## Immediate Priority (Do Now)
1. **Coverage gate strategy (P0)**
   - Coverage currently 6.73% vs fail-under 60%.
   - Decide whether to (a) narrow coverage scope to exercised modules or (b) expand tests incrementally.
   - Without this decision, CI will continue to fail despite 88/88 test success.

2. **Lock down ConfigManager defaults (P0)**
   - Now portable via `AICAN_CONFIG_DIR` and repo-local fallback.
   - Ensure CI sets `AICAN_CONFIG_DIR` explicitly to avoid accidental writes.

3. **Document test procedure (P0)**
   - Update README/CI docs with `setup_environment.sh` + pytest command to make reproduction trivial.

## Short-Term (This Week)
4. **Coverage tuning (H4, 2h)**
   - Option A: Use `--cov` include filters so only exercised modules count.
   - Option B: Add smoke tests targeting critical modules to raise coverage >60%.

5. **Setup script enhancements (H1, 1h)**
   - Add optional `--smoke` flag to run a quick subset and exit non-zero on failure.
   - Emit summarized dependency versions for auditing.

6. **CI integration (H2, 3h)**
   - Wire `setup_environment.sh` + smoke subset into Cloud Build Stage 0.
   - Store artifacts (e.g., `.env_status.json`) for traceability.

## Medium-Term (This Month)
7. **Full coverage roadmap (H2)**
   - Prioritize modules for new tests (agents, orchestrator, monetization).
   - Track progress until ≥60% target is realistic.

8. **Async fixture modernization (H3)**
   - `tests/conftest.py` still triggers `pytest-asyncio` deprecation warnings.
   - Update fixtures to recommended pattern to avoid future breakage.

9. **Graceful degradation (H5)**
   - Continue hardening ConfigManager + async helpers to handle missing services by default.

## Status Snapshot
| Metric | Value |
|--------|-------|
| Setup script | ✅ `scripts/setup_environment.sh` |
| Tests | ✅ 88/88 pass locally |
| Coverage | ❌ 6.73% (<60 fail-under) |
| Branch | `claude/assess-code-environment-016T1inFXSbHaqtoHMVWn9RG` |
| Latest commit | `1360d1b2a` (ConfigManager + teardown fix) |

**Readiness Verdict:** Tests are finally passing locally, but CI will continue to fail on coverage until we either focus the measurement or raise real coverage. This is the next gating item before KEEP-level environment readiness can be claimed.
