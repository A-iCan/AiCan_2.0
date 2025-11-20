# Adversarial Reality Check: Preflight Implementation
**Date:** 2025-11-20  
**Mode:** Adversarial, Devil's Advocate, Scientific  
**Correlation ID:** `cc-reality-check-preflight-20251120`

---

## Executive Summary

**Verdict:** Previous implementation **duplicated existing Bus v3 infrastructure**. The real gap is **execution/enforcement**, not missing infrastructure.

**Key Finding:**
- ✅ Bus v3 (`BusClientV3`, `BusMessageV3`) already exists and is production-grade
- ✅ Scientific Method framework exists (`scientific_pruner.py`, `monetization_sprint.py`)
- ✅ Team Bus Agent and H58/H59/H63 agents exist
- ❌ **Agents are not consistently using Bus v3 protocol**
- ❌ **Preflight loop is not enforced**
- ❌ **Monetization experiments are not being executed**

**Action:** Create minimal `cg_preflight_loop.py` that **uses existing Bus v3**, not new infrastructure.

---

## 1. What Already Exists (KEEP)

### 1.1. Bus v3 Infrastructure

**Already Production-Grade:**
- `BusClientV3` - Bus client with GitHub integration
- `BusMessageV3` - Message schema (CloudEvents-style)
- Team Bus Issue #525 - Canonical coordination surface
- Bus-fenced protocol (```bus ... ```)

**Evidence:**
- V3 Bus Coordination analysis rates it as "production-grade"
- Follows 2025 industry best practices (Anthropic orchestrator-worker pattern)
- Aligned with AWS EventBridge / Google EventArc

### 1.2. Scientific Method Framework

**Already Implemented:**
- `scripts/scientific_pruner.py` - NNP/KIO logic, anti-hallucination guardrails
- `scripts/monetization_sprint.py` - EV-based monetization experiments
- `.github/workflows/aican-scientific-gate.yml` - CI gate (spec, not active)
- Validation reports and experiment logging

**Evidence:**
- Prior validation: "Infrastructure: 100% complete ✅"
- Prior validation: "Execution: 0% complete ❌"

### 1.3. Agent Infrastructure

**Already Exists:**
- Team Bus Agent
- H58 (Code Review Agent)
- H59 (Product Agent)
- H63 (Cost Monitoring Agent)
- All rated "KEEP" with high NNP scores

---

## 2. What Was Wrong with Previous Implementation

### 2.1. Duplication

**Problem:**
- Created new `TeamBusClient` instead of using existing `BusClientV3`
- Created new `BusMessage` schema instead of using existing `BusMessageV3`
- Created new `BaseAgent` instead of leveraging existing agent infrastructure

**Impact:**
- Duplicate code paths
- Inconsistent protocols
- Maintenance burden

### 2.2. Missing the Real Gap

**Problem:**
- Focused on building new infrastructure
- Ignored that infrastructure already exists
- Did not address execution/enforcement gap

**Impact:**
- Wasted effort on duplicate code
- Did not solve the actual problem (agents not using bus)

---

## 3. Correct Approach: Minimal Preflight Loop

### 3.1. Use Existing Bus v3

**Action:**
- Use `BusClientV3` (not new `TeamBusClient`)
- Use `BusMessageV3` (not new `BusMessage`)
- Use existing bus-fenced protocol (```bus ... ```)

### 3.2. Create Minimal Preflight Loop

**Action:**
- Create `DevAge/tools/bus/cg_preflight_loop.py`
- Wraps `BusClientV3` (no new client code)
- Routes to existing scripts (`monetization_sprint.py`, `scientific_pruner.py`)
- Enforces preflight discipline (READ → ACK → EXECUTE → STATUS)

### 3.3. Focus on Execution

**Action:**
- Run `monetization_sprint.py` via bus tasks
- Run `scientific_pruner.py` via bus tasks
- Log results to bus STATUS messages
- Build execution history (n≥30 for statistical rigor)

---

## 4. Implementation Plan

### 4.1. Find Existing Bus v3 Code

**Task:**
1. Locate `BusClientV3` and `BusMessageV3` definitions
2. Understand existing bus-fenced parsing
3. Understand existing agent integration patterns

### 4.2. Create Minimal Preflight Loop

**Task:**
1. Create `DevAge/tools/bus/cg_preflight_loop.py`
2. Use `BusClientV3` to read/write
3. Map bus tasks to existing scripts
4. Post STATUS messages with results

### 4.3. Wire to Existing Scripts

**Task:**
1. Ensure `monetization_sprint.py` can be called programmatically
2. Ensure `scientific_pruner.py` can be called programmatically
3. Map bus task types to script invocations

---

## 5. Adversarial Verdict

**Previous Implementation:** ❌ **OMIT** (duplicated existing infrastructure)

**Correct Approach:** ✅ **INTEGRATE** (use existing Bus v3, add minimal preflight loop)

**Next Step:** Find Bus v3 code, create minimal `cg_preflight_loop.py` that uses it

---

**Status:** Reality Check Complete  
**Action:** Pivot to using existing Bus v3, create minimal preflight loop  
**Correlation ID:** cc-reality-check-preflight-20251120

