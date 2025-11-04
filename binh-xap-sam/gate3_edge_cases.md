# Gate 3 Edge Case Handling

## Edge Case 1: Baseline Takes 100+ Samples to Stabilize

**Scenario:** First 30 baseline samples show high variance

**Detection:**
```bash
# Calculate std dev of baseline samples
python3 -c "
import statistics
data = [float(x) for x in open('/tmp/baseline.txt').readlines()]
stdev = statistics.stdev(data)
mean = statistics.mean(data)
cv = (stdev / mean) * 100
print(f'Coefficient of Variation: {cv:.1f}%')
if cv > 20:
    print('⚠️  HIGH VARIANCE - NEED MORE SAMPLES')
"
```

**Response:**
1. Continue collecting baseline samples (50 total)
2. Recalculate metrics with larger n
3. Proceed with Phase 2 if variance stabilizes

---

## Edge Case 2: Endpoint Experiences Intermittent Failures

**Scenario:** Some curl requests timeout or get HTTP 500

**Detection:**
```bash
# Check curl error count
grep "Failed\|timeout\|error" /tmp/baseline.txt | wc -l
```

**Response:**
1. HALT all testing immediately
2. Rollback E3 changes
3. Contact user: "Endpoint experiencing intermittent failures"
4. Wait for user confirmation that endpoint is stable
5. Retry Phase 1 from beginning

---

## Edge Case 3: Improvement Below 10.00x in Phase 2

**Scenario:** Load tests show improvement only 8.5x instead of 13.80x

**Detection:** Early in Phase 2 load testing

**Response:**
1. Immediately trigger fallback: Apply C5 instead
2. Rerun Phase 2 with C5 candidate
3. If C5 also shows < 10.00x: Return to R&D
4. Post detailed analysis to Team Bus

---

## Edge Case 4: Statistical Significance Fails (n=3 shows p >= 0.05)

**Scenario:** Three test runs show inconsistent improvements

**Response:**
1. Increase sample size to n=5 (if time permits, adds 10 min)
2. Recalculate confidence intervals with larger n
3. Check for confounding variables (network congestion, other load)
4. If p < 0.05 achieved: Continue to PASS
5. If still p >= 0.05: Mark as INCONCLUSIVE, return to R&D

---

## Edge Case 5: Production Endpoint Goes Offline During Test

**Scenario:** Endpoint unreachable mid-execution (Phase 2 or 3)

**Response:**
1. IMMEDIATELY HALT all operations
2. Rollback all changes
3. Verify baseline endpoint is operational
4. Post incident to Team Bus
5. Await user investigation and confirmation
6. Cannot retry until endpoint stability confirmed

---

## Edge Case 6: Git Worktree Creation Fails

**Scenario:** Cannot create prod-e3-gate3 worktree

**Response:**
```bash
# Check for existing worktrees
git worktree list

# Remove any stale worktrees
git worktree remove prod-e3-gate3 2>/dev/null || true

# Try again with force cleanup
git worktree prune
git worktree add --track -b prod-e3-gate3 origin/main prod-e3-gate3
```

If still fails: Escalate to user, cannot proceed without worktree.

---

## Edge Case 7: Disk Space Runs Out During Results Collection

**Scenario:** /tmp disk fills up during test result writing

**Response:**
```bash
# Check available space
df -h /tmp

# If < 1GB available:
# 1. Stop testing
# 2. Archive results to external location
# 3. Free up disk space
# 4. Retry test phase
```

---

## Edge Case 8: Network Latency Spikes During Testing

**Scenario:** Individual requests show 10000ms+ latency (outliers)

**Response:**
1. Identify and flag outliers (> 3 sigma)
2. Continue collecting data
3. Use statistical methods to handle outliers:
   - IQR method (remove > Q3 + 1.5*IQR)
   - OR recalculate with outliers noted
4. Report both (with and without outliers) to Team Bus

---

## Summary Decision Tree

```
Is endpoint accessible?
├─ NO  → Rollback, contact user
└─ YES → Continue to Phase 1

Phase 1 baseline stable (< 20% CV)?
├─ NO  → Collect 50 samples (edge case 1)
└─ YES → Continue to Phase 2

Phase 2 improvement >= 10.00x?
├─ NO  → Trigger fallback (C5) (edge case 3)
└─ YES → Continue to Phase 3

Phase 3 statistical significance (p < 0.05)?
├─ NO  → Increase n to 5 samples (edge case 4)
└─ YES → PASS Gate 3
```
