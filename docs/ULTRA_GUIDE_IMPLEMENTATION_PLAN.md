# Ultra Guide Implementation Plan - Jules Task Families

**Date:** 2025-11-07  
**SOP:** v24.1  
**Correlation ID:** `ultra-guide-jules-integration-20251107-009`

---

## EXECUTIVE SUMMARY

Leverage Jules's 300-task/day capacity to build the definitive "Ultra Guide" for Binh Xap Xam through three parallelized task families:

1. **Ultra EV Mass Simulation** - 60 agents running strategic EV calculations
2. **Mass Content Generation** - Scenario database with 10,000+ hands
3. **Exhaustive QA & Logic Validation** - Foul-proofing and GTO validation

**Total Jules Capacity:** 300 tasks/day (60 concurrent)  
**Strategy:** Parallel execution across task families  
**Output:** Production-ready Ultra Guide with statistically validated advice

---

## TASK FAMILY 1: Ultra EV Mass Simulation

### Objective
Create high-resolution EV charts for every key strategic dilemma using mass simulation.

### Jules Workload: 60 Parallel Agents

**Agents 1-20: Two-Pair Dilemma**
- **Scope:** Most common strategic choice in Binh Xap Xam
- **Task Distribution:**
  - Agent 1: AA/KK pair combinations (split vs. stack)
  - Agent 2: AA/QQ combinations
  - Agent 3: AA/JJ combinations
  - ... (continue through all high-pair combinations)
  - Agent 20: 99/88 combinations
- **Simulation:** 100 million hands per agent
- **Output:** EV charts for split vs. stack decisions with blocker analysis
- **Deliverable:** JSON database of EV calculations per pair combination

**Agents 21-30: Royalty Chase**
- **Scope:** EV of chasing high-value royalties vs. foul risk
- **Task Distribution:**
  - Agent 21: 4-card Straight Flush in Middle + weak pair
  - Agent 22: 4-card Straight Flush in Back + weak pair
  - Agent 23: 3-card Straight Flush draw scenarios
  - ... (continue through royalty scenarios)
- **Simulation:** Calculate EV of forcing weak hands vs. breaking royalties
- **Output:** Risk/reward matrices for royalty decisions
- **Deliverable:** Royalty decision tree with EV calculations

**Agents 31-40: Surrender Threshold**
- **Scope:** Bottom 6.7% of hands (must-surrender category)
- **Task Distribution:**
  - Agent 31: Bottom 1% percentile analysis
  - Agent 32: Bottom 2% percentile analysis
  - ... (continue through bottom 10%)
- **Simulation:** High-resolution heatmap of surrender-eligible hands
- **Output:** Definitive surrender threshold database
- **Deliverable:** Hand combination database with surrender recommendations

**Agents 41-50: Multi-Pair Scenarios**
- **Scope:** 3-pair, 4-pair, 5-pair optimal settings
- **Task Distribution:**
  - Agent 41: 3-pair combinations (all variants)
  - Agent 42: 4-pair combinations
  - Agent 43: 5-pair combinations
  - ... (continue through complex multi-pair scenarios)
- **Simulation:** Validate GTO heuristics from statistical report
- **Output:** Optimal setting rules for multi-pair hands
- **Deliverable:** Multi-pair setting decision tree

**Agents 51-60: Blocker Analysis**
- **Scope:** Offensive blocker value calculations
- **Task Distribution:**
  - Agent 51: Ace blocker scenarios
  - Agent 52: King blocker scenarios
  - Agent 53: Queen blocker scenarios
  - ... (continue through blocker combinations)
- **Simulation:** Calculate EV impact of holding blockers
- **Output:** Blocker value matrices
- **Deliverable:** Blocker-based exploitation database

### Integration Requirements
- Monte Carlo simulation engine (100M+ hands per scenario)
- EV calculation using 1-6 scoring system
- Scoop probability estimation
- Foul risk assessment
- Blocker probability calculations

### Acceptance Criteria
- ✅ 60 simulation tasks completed
- ✅ EV charts generated for all strategic dilemmas
- ✅ Data validated against GTO baseline from statistical report
- ✅ Performance: < 5 minutes per simulation task
- ✅ Output format: JSON database compatible with BSX backend

---

## TASK FAMILY 2: Mass Content Generation

### Objective
Build massive, interactive practice library using GTO heuristics as templates.

### Jules Workload: 100 Parallel Agents

**Agents 1-20: 5-Pair Hand Generation**
- **Task:** Generate 500 unique 13-card JSON examples fitting 5-pair structure
- **Template:** GTO heuristic: (Highest Pair + Kicker) / Front; (3rd & 4th pairs) / Middle; (2nd & 5th pairs) / Back
- **Output:** 10,000 total 5-pair hand examples
- **Validation:** All hands must be valid (no duplicates, correct structure)

**Agents 21-40: 4-Pair Hand Generation**
- **Task:** Generate 500 unique 13-card JSON examples fitting 4-pair structure
- **Template:** GTO heuristic: 2nd Pair / Front; Highest Pair / Middle; Two Lowest Pairs / Back
- **Output:** 10,000 total 4-pair hand examples
- **Validation:** All hands must be valid

**Agents 41-60: 3-Pair Hand Generation**
- **Task:** Generate 500 unique 13-card JSON examples fitting 3-pair structure
- **Template:** GTO heuristics for 3-pair optimal settings
- **Output:** 10,000 total 3-pair hand examples
- **Validation:** All hands must be valid

**Agents 61-80: Nightmare Hand Generation**
- **Task:** Generate 1,000 "nightmare" hands for complex fouling scenarios
- **Examples:**
  - Three straights of different ranks
  - Full House with weak remaining cards
  - Multiple flush draws competing
- **Output:** 20,000 total nightmare hand examples
- **Validation:** Hands must be strategically challenging

**Agents 81-100: Natural Hand Generation**
- **Task:** Generate examples of "Naturals" (Sảnh Rồng/Dragon, 6-Pairs, 3-Flushes)
- **Output:** 10,000 total natural hand examples
- **Validation:** All naturals correctly identified

### Integration Requirements
- JSON schema for hand representation
- GTO heuristic validation
- Duplicate detection
- Structure validation (13 cards, valid ranks/suits)

### Acceptance Criteria
- ✅ 50,000+ unique hand examples generated
- ✅ All hands validated against GTO heuristics
- ✅ No duplicate hands
- ✅ JSON format compatible with BSX backend
- ✅ Performance: < 1 minute per generation task

---

## TASK FAMILY 3: Exhaustive QA & Logic Validation

### Objective
Brute-force QA to ensure 100% foul-proof and GTO-compliant hand-setter.

### Jules Workload: 300 Parallel Agents (Full Daily Capacity)

**Agents 1-100: Foul-Proofing**
- **Task:** Generate 10,000 intentionally fouled hands
- **Examples:**
  - Middle > Back (invalid)
  - Front > Middle (invalid)
  - Front > Back (invalid)
- **Validation:** Feed to `SetHand()` function, verify app NEVER suggests foul
- **Output:** Foul-proofing test results and edge cases
- **Deliverable:** Foul-proofing certification report

**Agents 101-200: Heuristic Validation**
- **Task:** Validate 5-pair, 4-pair, 3-pair hand examples against GTO heuristics
- **Input:** 500 hand examples per agent (from Task Family 2)
- **Validation:** Verify app's suggested set matches GTO-approved heuristic 100%
- **Output:** Heuristic compliance report
- **Deliverable:** GTO compliance certification

**Agents 201-250: Natural Hand Detection**
- **Task:** Generate 1,000 natural hands (Dragon, 6-Pairs, 3-Flushes)
- **Validation:** Verify app immediately identifies naturals without user input
- **Output:** Natural detection accuracy report
- **Deliverable:** Natural detection certification

**Agents 251-300: Edge Case Testing**
- **Task:** Test extreme edge cases
- **Examples:**
  - All same suit (13-card flush)
  - All same rank (impossible but test validation)
  - Minimum strength hands (2-3-4-5-6-7-8-9-T-J-Q-K-A)
- **Validation:** Verify app handles all edge cases gracefully
- **Output:** Edge case test results
- **Deliverable:** Edge case handling certification

### Integration Requirements
- Automated test framework
- Foul detection logic
- GTO heuristic matching
- Natural hand detection
- Edge case handling

### Acceptance Criteria
- ✅ 100% foul-proof (zero fouls suggested)
- ✅ 100% GTO compliance (all heuristics match)
- ✅ 100% natural detection accuracy
- ✅ All edge cases handled gracefully
- ✅ Performance: < 2 seconds per validation task

---

## IMPLEMENTATION PHASES

### Phase 1: Foundation (Week 1)
- Set up simulation infrastructure
- Create hand generation templates
- Build QA test framework
- Dispatch Task Family 1 (Agents 1-20: Two-Pair Dilemma)

### Phase 2: Content Generation (Week 2)
- Dispatch Task Family 2 (Mass Content Generation)
- Validate generated hands
- Build scenario database
- Integrate with BSX backend

### Phase 3: QA & Validation (Week 3)
- Dispatch Task Family 3 (Exhaustive QA)
- Run foul-proofing tests
- Validate GTO compliance
- Generate certification reports

### Phase 4: Integration (Week 4)
- Integrate EV charts into Ultra Guide
- Deploy scenario database
- Add "Jules-Certified" badge
- Launch Ultra Guide feature

---

## JULES CAPACITY ALLOCATION

**Daily Capacity:** 300 tasks/day, 60 concurrent

**Week 1 Allocation:**
- Day 1-2: Task Family 1 (Agents 1-20) - 20 tasks
- Day 3-4: Task Family 1 (Agents 21-30) - 10 tasks
- Day 5-7: Task Family 1 (Agents 31-40) - 10 tasks
- **Total Week 1:** 40 tasks

**Week 2 Allocation:**
- Day 1-2: Task Family 1 (Agents 41-50) - 10 tasks
- Day 3-4: Task Family 1 (Agents 51-60) - 10 tasks
- Day 5-7: Task Family 2 (Agents 1-100) - 100 tasks
- **Total Week 2:** 120 tasks

**Week 3 Allocation:**
- Day 1-5: Task Family 3 (Agents 1-300) - 300 tasks
- **Total Week 3:** 300 tasks

**Week 4 Allocation:**
- Integration and validation tasks
- **Total Week 4:** 50 tasks

**Total Capacity:** 510 tasks over 4 weeks (within 300/day limit)

---

## DELIVERABLES

### 1. EV Charts Database
- JSON database of EV calculations
- Strategic decision matrices
- Blocker value calculations
- Surrender threshold heatmap

### 2. Scenario Database
- 50,000+ unique hand examples
- Categorized by hand structure
- GTO-validated
- JSON format compatible with BSX backend

### 3. QA Certification Reports
- Foul-proofing certification (100% accuracy)
- GTO compliance certification (100% match)
- Natural detection certification (100% accuracy)
- Edge case handling certification

### 4. Ultra Guide Integration
- EV-based decision engine
- Scenario-of-the-Day feature
- Practice Mode with 10,000+ scenarios
- "Jules-Certified" badge

---

## SUCCESS METRICS

### Phase 1 Success Criteria
- ✅ 60 simulation tasks completed
- ✅ EV charts generated for all strategic dilemmas
- ✅ Data validated against GTO baseline

### Phase 2 Success Criteria
- ✅ 50,000+ unique hand examples generated
- ✅ All hands validated against GTO heuristics
- ✅ Scenario database integrated with BSX backend

### Phase 3 Success Criteria
- ✅ 100% foul-proof (zero fouls suggested)
- ✅ 100% GTO compliance (all heuristics match)
- ✅ 100% natural detection accuracy

### Phase 4 Success Criteria
- ✅ Ultra Guide feature launched
- ✅ EV charts integrated
- ✅ Scenario database deployed
- ✅ "Jules-Certified" badge displayed

---

## RISKS AND MITIGATION

### Risk 1: Jules Capacity Exhaustion
**Mitigation:** Stagger task families across weeks, prioritize critical tasks

### Risk 2: Simulation Accuracy
**Mitigation:** Validate against known GTO baselines, cross-check results

### Risk 3: Content Quality
**Mitigation:** Automated validation, manual review of sample outputs

### Risk 4: Integration Complexity
**Mitigation:** Phased integration, comprehensive testing at each phase

---

## NEXT STEPS

1. **Create Jules Task Specifications** for each task family
2. **Set up simulation infrastructure** (Monte Carlo engine)
3. **Build hand generation templates** (GTO heuristic-based)
4. **Create QA test framework** (automated validation)
5. **Dispatch Phase 1 tasks** (Two-Pair Dilemma simulation)

---

**Status:** ✅ **PLAN COMPLETE - ACCELERATED TO 2-DAY TIMELINE**

**Timeline:** 2 days (accelerated from 4 weeks)  
**Day 1:** 300 tasks (full capacity)  
**Day 2:** 210 tasks (completion + integration)  
**Total:** 510 tasks over 2 days

**Dispatch Script:** `scripts/dispatch-ultra-guide-2day.sh`  
**Dispatch Schedule:** `docs/ULTRA_GUIDE_2DAY_DISPATCH_SCHEDULE.md`

