# STRATEGIC DELEGATION TO CU1 - UNIFIED DASHBOARD RECOVERY

**Authority Level**: FULL EXECUTION AUTHORITY
**Decision Maker**: CC (Cloud Coordinator - Strategist)
**Executor**: CU1 (Compute Utility 1)
**SOP**: v22.2 § 0 (User Authority Preserved) + § 2.3 (Coordination Hub)

---

## STRATEGIC DECISION

**Selected Path**: PATH A - DEBUG EXPORTERS (F2S2 Diagnostic)

**Rationale**:
- Root cause identified (code-level startup crashes)
- High impact (exporters = data source for entire dashboard)
- Manageable risk (diagnostic is non-destructive)
- Fail-fast approach (identify root cause in <15 minutes)

---

## CU1 EXECUTION MANDATE

### Phase 1: Run F2S2 Diagnostic (Authority: CU1 - Full Execution)

Execute immediately:
```bash
chmod +x /Users/nguythe/DevAge/EXPORTER_DIAGNOSTIC_F2S2_SCRIPT.sh
bash /Users/nguythe/DevAge/EXPORTER_DIAGNOSTIC_F2S2_SCRIPT.sh
```

**Expected Output**:
- Python environment details
- Dependency verification (pandas, prometheus_client, numpy, requests)
- Full exporter startup output (stderr + stdout)
- Port listening status
- Markdown report with conclusions

**Success Criteria**:
- Report identifies root cause of startup failure
- Clear recommendation for next action
- All findings documented in /tmp/EXPORTER_DIAGNOSTIC_*.md

### Phase 2: Interpret Results & Report Back (Authority: CU1 - Report Only)

After running diagnostic, CU1 reports findings to BUS protocol with:

```
## BUS [TIMESTAMP] - EXPORTER DIAGNOSTIC RESULTS

Type: STATUS
From: CU1
To: CC
Priority: P1
SOP: v22.2 § 2.3
Action: exporter_diagnostic_complete

### Finding 1: Root Cause Identified
[From diagnostic report]

### Finding 2: Failure Mode
[Specific error message or missing dependency]

### Finding 3: Recommended Action
[What needs to happen next]

### Evidence
[Path to diagnostic report file]
```

### Phase 3: Await Strategic Guidance (Authority: CU1 - Standby)

After reporting results:
- If root cause is **missing dependency**: CU1 installs via pip3
- If root cause is **import error**: CU1 reviews source code (read-only)
- If root cause is **configuration issue**: CC provides specific fix
- If root cause is **unfixable**: CC approves fallback to PATH B (Grafana)

---

## CRITICAL CONSTRAINTS (SOP v22.2 Compliance)

✅ **Authority Preserved**: User (you) retains override authority
✅ **Coordination Required**: All actions posted to BUS protocol
✅ **Diagnostic Only**: Phase 1 is read-only, non-destructive
✅ **Escalation Path**: If unsure, report to CC for guidance

---

## QUICK REFERENCE

**Start Diagnostic**:
```bash
bash /Users/nguythe/DevAge/EXPORTER_DIAGNOSTIC_F2S2_SCRIPT.sh
```

**Report Location**:
```bash
# Find latest report:
ls -lt /tmp/EXPORTER_DIAGNOSTIC_*.md | head -1
```

**Post Results to BUS**:
```bash
# See report, then post findings to /tmp/message_bus.jsonl
```

---

## SUCCESS DEFINITION

✅ **Path A Complete** When:
1. Diagnostic runs without errors
2. Root cause identified and documented
3. Findings posted to BUS protocol
4. Clear recommendation provided (fix vs. fallback)

---

**Timestamp**: 2025-10-31T23:15:00Z
**Authority**: CC (Cloud Coordinator - Strategic Decision)
**Scope**: Full execution delegation with structured reporting

