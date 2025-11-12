# CD Team Briefing: 1-Sentence Handoff

**For**: Next CD session with engineering team
**Use this**: One clear sentence to align team before Phase 3

---

## THE 1-LINER

**CD to Team**:
> "Before Phase 3 measurement starts, we MUST fix 4 critical issues (LOCKING race condition via flock(), clarify Phase 1 design vs execution in docs, create infrastructure validation script, define auth threshold statistically), use PHASE2_CORRECTIONS_AND_ACTIONS.md and ADVERSARIAL_ANALYSIS_PHASE2_COMPLETION_20251028.md in /Users/nguythe/DevAge as your roadmap, validate all scripts with `bash -n` and test auto-rollback in staging, deploy to /Users/nguythe/DevAge/tests/phase2_harnesses/ for Phase 3, and DO NOT use any status claims as proof (structure ≠ behavior) until we have execution traces from actual test runs."

---

## SHORTER VERSION (If 1 sentence is too long)

**CD to Team**:
> "Fix 4 critical issues (LOCKING flock(), Phase 1 docs clarity, infrastructure validation, auth threshold stats) per PHASE2_CORRECTIONS_AND_ACTIONS.md, validate scripts with `bash -n`, test auto-rollback in staging, use /Users/nguythe/DevAge/tests/phase2_harnesses/ for Phase 3, and remember: designed ≠ verified until we execute."

---

## KEY COMPONENTS FOR CD TO COMMUNICATE

**Directory**: `/Users/nguythe/DevAge`
**Tools to USE**:
- `bash -n` (syntax validation)
- `flock` command (atomic locking)
- Prometheus/Kubernetes (validation script will check)

**Tools NOT to use**:
- Status file assertions (verify with actual execution)
- Theoretical claims without evidence
- Threshold "unauthorized > 0" (needs statistical basis)

**Files to USE**:
- `PHASE2_CORRECTIONS_AND_ACTIONS.md` (exact fixes)
- `ADVERSARIAL_ANALYSIS_PHASE2_COMPLETION_20251028.md` (why fixes needed)
- `CD_PHASE3_QUICKSTART_HANDOFF.md` (execution guide)

**Files NOT to use**:
- Don't claim Phase 1 tests "passed" (only designed)
- Don't say system is "ready to execute" (untested)
- Don't trust "unauthorized > 0" threshold (unjustified)

**Key Phrase to Drill**: "Structure without behavior is worthless" (CLAUDE.md Golden Rule)

---

