# SOP Version History

**Current SOP:** `SOPv25.md` (v25.0) + `SOPv25.1.md` (v25.1 operational checklists)  
**Global Instructions:** `CLAUDE.md` (CONTEXT framework)  
**Last Updated:** 2025-11-08  
**Location:** `/workspaces/DevAge/docs/sop/`

---

## Version Timeline

### v25.1 (Current) - 2025-11-08
**File:** `docs/sop/SOPv25.1.md`  
**Type:** Pure Operational Checklists (~4.8KB)  
**Status:** ✅ ACTIVE

**Key Features:**
- Separation of concerns: Operational checklists only
- Before-every-task procedure (6 steps)
- Start/stop subagents
- Deploy with canary + rollback
- Ground claims (Google Ultra script)
- Jules reasoning (Claude Max script)
- Emergency procedures
- Quick reference

**Separation:**
- `CLAUDE.md`: Global instructions (CONTEXT framework, ~7.2KB)
- `SOPv25.1.md`: Operational checklists only (~4.8KB)
- `SOPv25.md`: Full operational procedures (retained for reference)

### v25.0 - 2025-11-07
**File:** `docs/sop/SOPv25.md`  
**Based on:** v24.1 + CONTEXT framework operational procedures  
**Status:** ✅ ACTIVE (retained for reference)

**Key Updates:**
- CONTEXT framework implementation (C-O-N-T-E-X-T)
- C³ protocol (Communicate→Coordinate→Collaborate)
- Schema v3 message format
- Model allocation: Haiku 70%, Sonnet 25%, Opus 5%
- Jules capacity math corrected (10.3% utilization)
- Agent roles table with model assignments
- Golden Signals thresholds defined
- H₀M validation requirements (n≥300, p<0.01)

**Evidence:** Operational procedures for multi-agent coordination

---

### v24.1 - 2025-11-05
**File:** `docs/sop/SOP_CURRENT.md`  
**Based on:** v24.0 + Phase One Validation amendments  
**Status:** ✅ ACTIVE

**Key Updates:**
- Reclassified tools (Gemini API as VERIFIED)
- Quality gates (performance + quality thresholds)
- CONTEXT framework for repository guidance
- Bus compliance mandatory structure
- Evidence requirements for all H0M decisions

**Evidence:** Phase One Validation (Run 19090334903, 4/4 tests passed)

---

### v24.0 - 2025-11-04
**File:** `docs/archive/sop_history/SOP_V24.md`  
**Status:** Superseded by v24.1

**Key Features:**
- Autonomous Validation Engine (AVE)
- Statistical validation (H0M protocol)
- Subscription-first routing
- Ephemeral sandbox execution
- Telemetry-driven decisioning

---

### v23.0 - 2025-11-03
**File:** `docs/archive/sop_history/SOP_V23.md`  
**Status:** Superseded by v24.0

**Key Features:**
- Anti-hallucination framework
- Evidence-based decision-making
- NNP scoring (Keep/Integrate/Omit)
- F²S² principles (Fast, Safe, Simple, Scalable)
- Core agent definitions (17 agents)

---

### v22.x Series - 2025-10-28 to 2025-11-02
**Files:** `docs/archive/sop_history/SOP_V22*.md`  
**Versions:** v22.0, v22.1, v22.2, v22.2.3  
**Status:** Deprecated

**Key Evolution:**
- v22.0: Initial IFF protocol
- v22.1: KASD decision framework
- v22.2: Enhanced agent architecture
- v22.2.3: Critical lessons on hallucinations

---

### v18.0 and Earlier - Pre-October 2025
**Files:** `docs/archive/sop_history/SOP_V*.md`  
**Versions:** v13, v14, v18  
**Status:** Historical

**Note:** Early SOP versions, kept for historical reference only.

---

## Archive Location

**All historical SOPs:** `/Users/nguythe/DevAge/docs/archive/sop_history/`

**Index:**
```
docs/archive/sop_history/
├── SOP_V13.md
├── SOP_V14.md
├── SOP_V18.md
├── SOP_V22.md
├── SOP_V22_1.md
├── SOP_V22_2_3.md
├── SOP_V23.md
└── SOP_V24.md
```

---

## Usage

**For Current Work:**
- Always reference: `docs/sop/SOPv25.md`
- Never reference archived versions
- Check CHANGELOG for version history

**For Historical Research:**
- See: `docs/archive/sop_history/`
- Each version preserved for reference
- Do not use for active work

---

## Version Control

**Amendment Process:**
1. Test changes (Phase validation)
2. Document evidence (H0M protocol)
3. Update SOPv25.md (or create new version)
4. Update this CHANGELOG
5. Archive previous version (if major change)
6. Commit with correlation ID

**Next Version:** v25.1 (when amendments needed)

---

**Created:** 2025-11-05 (CPP #60, Phase Three)  
**Purpose:** Single source of truth for SOP version history  
**Correlation:** cursor-user-1-restructure-phase-three

