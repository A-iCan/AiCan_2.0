# P0 BLOCKER: Dual Bus Schema Implementation Conflict

**Priority:** P0 (Critical Blocker)
**Status:** Identified, resolution needed
**Impact:** Zero interoperability between bus clients
**Discovered:** 2025-11-16 (Adversarial Analysis)

---

## Problem Statement

Two **incompatible** v3 bus schema implementations exist in the repository:

1. **`aican/orchestrator/bus_schema_v3.py`** (Legacy)
2. **`aican/bus/schema_v3_1.py`** (Current)

**Critical issue:** Messages validated by one schema will **FAIL** validation by the other, creating zero interoperability.

---

## Evidence

### Schema 1: `aican/orchestrator/bus_schema_v3.py`

```python
class BusMessageV3(BaseModel):
    schema: str = "v3"
    type: Literal["STATUS", "COORDINATION", "ACK", ...]  # ← "type"
    actor: Actor  # ← "actor" (enum: CC, CU, CG)
    target: List[str]  # ← "target"
    priority: Priority  # ← enum (P0, P1, P2)
    correlation_id: str
    idempotency_key: str
    timestamp: str
    ...
```

**Used by:**
- `aican/orchestrator/bus_client.py`
- `tests/test_bus_schema_v3.py` (534 lines, comprehensive tests)

---

### Schema 2: `aican/bus/schema_v3_1.py`

```python
class BusMessageV3_1(BaseModel):
    schema: str = "v3.1"
    kind: Literal["DIRECTIVE", "STATUS", "ACK", ...]  # ← "kind" (not "type")
    role: str  # ← "role" (not "actor")
    from_: str = Field(..., alias="from")
    to: List[str]  # ← "to" (not "target")
    priority: int = Field(ge=0, le=9)  # ← int 0-9 (not enum)
    correlation_id: str
    idempotency_key: str
    ts: str  # ← "ts" (not "timestamp")
    event_type: Optional[str]  # ← NEW field
    intent: Optional[str]  # ← NEW field
    causation_id: Optional[str]  # ← NEW field
    data: Optional[Dict]  # ← NEW field
    ...
```

**Created:** Commit e7803fb9a (2025-11-16)
**Used by:**
- `aican/bus/priority.py`
- `tools/validate_bus_v3_1.py` (this PR)

---

## Incompatibility Matrix

| Concept | Schema 1 (orchestrator) | Schema 2 (bus) | Compatible? |
|---------|-------------------------|----------------|-------------|
| Sender identity | `actor: Actor` | `role: str` | ❌ Field name mismatch |
| Recipients | `target: List[str]` | `to: List[str]` | ❌ Field name mismatch |
| Message type | `type: str` | `kind: str` | ❌ Field name mismatch |
| Priority | `priority: Priority` (enum) | `priority: int` (0-9) | ⚠️ Type mismatch |
| Timestamp | `timestamp: str` | `ts: str` | ❌ Field name mismatch |
| Schema version | `"v3"` | `"v3"` or `"v3.1"` | ⚠️ Ambiguous |

**Result:** Messages from schema 1 cannot be parsed by schema 2, and vice versa.

---

## Impact Analysis

### Current State

**Schema 1 (orchestrator):**
- ✅ Has comprehensive tests (`tests/test_bus_schema_v3.py`, 534 lines)
- ✅ Used by `bus_client.py`
- ✅ CloudEvents-inspired (industry standard)
- ❌ No new fields (event_type, intent, causation_id)

**Schema 2 (bus):**
- ✅ Has v3.1 enhancements (event_type, intent, data)
- ✅ More recent (commit e7803fb9a)
- ✅ Priority system refinement (0-9 with SLOs)
- ❌ No tests updated to use it
- ❌ Breaking changes vs. v3

### Consequences

1. **Bus clients incompatible**
   - Code using `bus_client.py` creates messages with `actor`, `target`, `type`
   - Code using `schema_v3_1.py` expects `role`, `to`, `kind`
   - **Result:** Runtime ValidationError

2. **Test coverage gap**
   - Tests validate schema 1, production code may use schema 2
   - False confidence in validation

3. **Developer confusion**
   - Which schema is canonical?
   - Import `from aican.orchestrator.bus_schema_v3` or `from aican.bus.schema_v3_1`?

4. **Blocks E1 experiment**
   - Validator (`tools/validate_bus_v3_1.py`) uses schema 2
   - Existing bus messages may use schema 1 conventions
   - G3_malformed_messages metric is unreliable

---

## Root Cause

**Timeline:**
1. Original v3 schema created in `aican/orchestrator/`
2. Commit e7803fb9a created **new** v3.1 schema in `aican/bus/`
3. No migration plan or deprecation notice
4. Both schemas coexist

**Why it happened:**
- Rapid iteration without schema versioning strategy
- No schema migration testing
- Separate directories (`orchestrator/` vs. `bus/`) led to parallel development

---

## Resolution Options

### Option A: Migrate to schema_v3_1.py (Recommended)

**Effort:** 2-4 hours
**Risk:** Medium (breaking change, but tests catch issues)

**Steps:**
1. Deprecate `aican/orchestrator/bus_schema_v3.py`
2. Update `aican/orchestrator/bus_client.py` to import from `aican/bus/schema_v3_1`
3. Update `tests/test_bus_schema_v3.py` to test v3.1 models
4. Add migration guide for field name changes:
   - `actor` → `role`
   - `target` → `to`
   - `type` → `kind`
   - `timestamp` → `ts`
   - `priority: Priority` → `priority: int` (convert P0→9, P1→5, P2→2)
5. Run full test suite
6. Update all bus message creators

**Pros:**
- Single source of truth (v3.1 becomes canonical)
- Keeps new features (event_type, intent, causation_id)
- Cleaner long-term

**Cons:**
- Breaking change requires migration
- Must update existing bus messages

---

### Option B: Merge into unified v4

**Effort:** 4-8 hours
**Risk:** High (more complex, new schema version)

**Steps:**
1. Create `aican/bus/schema_v4.py`
2. Support backward compatibility with both v3 and v3.1
3. Deprecate both old schemas
4. Migrate gradually

**Pros:**
- Clean break, clear versioning
- Backward compatibility built-in

**Cons:**
- Higher effort
- Introduces another schema version
- Migration complexity

---

### Option C: Maintain both (❌ NOT RECOMMENDED)

**Effort:** Minimal upfront, high long-term
**Risk:** Critical (technical debt accumulates)

**Why not:**
- Violates Single Source of Truth
- Ongoing confusion for developers
- E1 metrics unreliable
- Test coverage gaps persist

---

## Recommended Resolution: Option A

**Rationale:**
- Lower effort than Option B
- v3.1 is more recent and has needed features
- Clear migration path
- Blocks E1 experiment until resolved

**Acceptance Criteria:**
- [ ] Only ONE `BusMessageV3` / `BusMessageV3_1` class exists
- [ ] All tests pass with unified schema
- [ ] `bus_client.py` uses unified schema
- [ ] Validator works on existing bus messages
- [ ] Migration guide documented

---

## Migration Plan (Option A)

### Phase 1: Prepare (30 min)
1. Document field mappings (above)
2. Identify all imports of `aican/orchestrator/bus_schema_v3`
3. Create migration checklist

### Phase 2: Update Bus Client (1 hour)
1. Edit `aican/orchestrator/bus_client.py`:
   ```python
   # OLD:
   from aican.orchestrator.bus_schema_v3 import BusMessageV3

   # NEW:
   from aican.bus.schema_v3_1 import BusMessageV3_1 as BusMessageV3
   ```
2. Update all message creation calls:
   ```python
   # OLD:
   msg = BusMessageV3(
       actor=Actor.CC,
       target=["ALL"],
       type=MessageType.STATUS,
       ...
   )

   # NEW:
   msg = BusMessageV3_1(
       role="CC",
       to=["ALL"],
       kind="STATUS",
       ...
   )
   ```

### Phase 3: Update Tests (1-2 hours)
1. Edit `tests/test_bus_schema_v3.py`:
   ```python
   # OLD:
   from aican.orchestrator.bus_schema_v3 import BusMessageV3

   # NEW:
   from aican.bus.schema_v3_1 import BusMessageV3_1
   ```
2. Update all test assertions for field name changes
3. Run tests: `pytest tests/test_bus_schema_v3.py -v`

### Phase 4: Deprecate Old Schema (15 min)
1. Add deprecation warning to `aican/orchestrator/bus_schema_v3.py`:
   ```python
   import warnings
   warnings.warn(
       "aican.orchestrator.bus_schema_v3 is deprecated. "
       "Use aican.bus.schema_v3_1 instead.",
       DeprecationWarning,
       stacklevel=2
   )
   ```

### Phase 5: Validate (30 min)
1. Run full test suite: `pytest`
2. Run validator on bus files: `python tools/validate_bus_v3_1.py DevAge/bus/outbox/bus_outbox.jsonl`
3. Check for import errors: `rg "from aican.orchestrator.bus_schema_v3" --type py`

---

## Timeline

**Estimated total:** 2-4 hours
**Priority:** P0 (blocks E1 experiment)
**Owner:** TBD
**Deadline:** Before E1 baseline collection starts

---

## Testing Checklist

After migration:
- [ ] All tests pass (`pytest`)
- [ ] No imports of old schema (`rg "orchestrator.bus_schema_v3"`)
- [ ] Validator works on bus outbox
- [ ] `bus_client.py` creates valid v3.1 messages
- [ ] Priority conversion tested (P0/P1/P2 → 9/5/2)
- [ ] Backward compatibility: v3 messages can be read
- [ ] Forward compatibility: v3.1 messages validate

---

## References

- **Adversarial Analysis:** `/docs/ADVERSARIAL_ANALYSIS_SCIENTIFIC_METHOD.md` (Section 3)
- **Schema 1 (orchestrator):** `/aican/orchestrator/bus_schema_v3.py`
- **Schema 2 (bus):** `/aican/bus/schema_v3_1.py`
- **Tests:** `/tests/test_bus_schema_v3.py`
- **Bus Client:** `/aican/orchestrator/bus_client.py`
- **Validator:** `/tools/validate_bus_v3_1.py`

---

## Action Items

1. **Immediate (this PR):**
   - [x] Document conflict (this file)
   - [x] File GitHub issue as P0 blocker
   - [ ] Add to project board / sprint

2. **Follow-up PR (before E1 baseline):**
   - [ ] Execute migration plan (Option A)
   - [ ] Update tests
   - [ ] Validate all imports
   - [ ] Run validator on production bus files
   - [ ] Close this issue

---

**Status:** Documented, awaiting resolution
**Blocker for:** E1 experiment baseline collection, G3 metric measurement
**Filed:** 2025-11-16
**Severity:** P0 (Critical)
