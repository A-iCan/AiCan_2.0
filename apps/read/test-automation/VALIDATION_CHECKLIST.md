# 🔬 Validation Checklist (Before Making Claims)

**Created:** 2025-10-27  
**Purpose:** Prevent over-claiming without validation (learned the hard way 3 times!)

---

## ❌ DO NOT CLAIM WITHOUT:

### Statistical Claims
- [ ] **n ≥ 30** for significance (NOT n=3!)
- [ ] **Confidence intervals** calculated and reported
- [ ] **P-values** tested (if claiming significance)
- [ ] **Power analysis** done (for production claims)
- [ ] **Effect sizes** measured

### Performance Claims  
- [ ] **Baseline measured** (can't claim "faster" without baseline)
- [ ] **Multiple runs** (not just 1 measurement)
- [ ] **Real-world conditions** (not just synthetic tests)
- [ ] **Variance reported** (not just point estimates)

### Capability Claims
- [ ] **Actually tested** (not just "code exists")
- [ ] **Edge cases covered** (not just happy path)
- [ ] **Failure modes tested** (not just successes)
- [ ] **Production-like conditions** (not just dev environment)

### Guarantee Claims
- [ ] **100% test coverage** for claimed scenarios
- [ ] **Formal verification** OR exhaustive testing
- [ ] **Failure recovery tested**
- [ ] **Use "capability" not "guarantee"** (unless truly exhaustive)

---

## ✅ ACCEPTABLE CLAIM FORMATS:

### Instead of: "Validated with 3 experiments"
**Say:** "Tested with 3 experiments (n=3, validation requires 30+)"

### Instead of: "66.7% success rate"
**Say:** "2/3 success (95% CI: 13-100%, not statistically significant)"

### Instead of: "Zero regression guarantee"  
**Say:** "Rollback capability (tested 3/10 scenarios, 30% coverage)"

### Instead of: "Exponential progress"
**Say:** "1.5 experiments/hour (1 measurement, baseline needed for comparison)"

### Instead of: "Production-ready"
**Say:** "Proof-of-concept (30% production checklist complete)"

---

## 🎯 GRADING RUBRIC:

**Before claiming, grade yourself:**

- **A:** All validation criteria met, evidence-based, honest about limitations
- **B:** Most criteria met, some gaps acknowledged
- **C:** Some validation, significant gaps, optimistic
- **D:** Minimal validation, mostly assumptions
- **F:** No validation, claims without evidence

**Rule:** Don't publish claims graded below B-

---

## 📊 OUR TRACK RECORD (Learn from mistakes!):

### Mistake 1: Field Test Automation
- ❌ Claimed "validated" with n=3  
- ❌ Reported "66.7%" without CI
- ❌ Claimed "exponential progress" with 1 data point
- **Grade:** F (2 hours later: corrected)

### Mistake 2: Scientific Method Framework
- ❌ Claimed "validated" with n=3 again!
- ❌ Claimed "zero regression guarantee" with 10% coverage
- ❌ Claimed "production-ready" with 30% checklist
- **Grade:** F (immediately caught via adversarial assessment)

### Mistake 3: (Future)
- ✅ Use this checklist!
- ✅ Grade yourself honestly
- ✅ Report limitations upfront

---

## 💡 KEY LESSONS:

1. **Build → Validate → Claim** (NOT: Build → Claim → Validate later)
2. **n=3 is NEVER statistically significant**
3. **Always report uncertainty** (confidence intervals, not point estimates)
4. **Baseline comparisons required** (can't claim "better" without measuring "worse")
5. **Test coverage matters** (1 test ≠ "guarantee")
6. **Be honest about limitations** (builds trust, not hype)

---

**Use this checklist BEFORE every claim. Future you will thank past you!** 🎯
