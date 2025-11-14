# V6 GTO-Ops Parallel Development Directives

## Overview

This document contains directives for 6 parallel CU agents (CU-02 through CU-07) working on V6 GTO-Ops engine development using Claude async credits.

**Mission**: Build production-grade V6 GTO-Ops engine components in parallel to maximize 900 Claude async credit utilization.

**Timeline**: 5 days (credits expiring)

**Approach**: Hypothesis-driven R&D using H10-H60 from Jules Bot queue

---

## Agent Assignments

### CU-02: GTO-Specials Agent

**Worktree**: `worktrees/V6-GTO-Specials`  
**Branch**: `feat/V6-GTO-Specials`  
**Hypotheses**: H10-H19 (Specials Detection)

**Directive**:
> "Using Claude async credits, build production-grade, *rigorous* detectors for 'Three Flushes' (H14), 'Three Straights', and 'Six Pairs'. This must solve the NP-hard partitioning problem, not the simple heuristic."

**Key Tasks**:
- Implement rigorous 5-5-3 partition checker for Three Flushes
- Implement rigorous 5-5-3 partition checker for Three Straights  
- Implement rigorous pair-counting algorithm for Six Pairs
- Add comprehensive test coverage (property-based testing)
- Document algorithmic complexity and correctness proofs

**Success Criteria**:
- All special hand detectors pass 100% of test cases
- Algorithmic complexity documented
- Zero false positives/negatives on golden test set

---

### CU-03: GTO-EV-Core Agent

**Worktree**: `worktrees/V6-GTO-EV-Core`  
**Branch**: `feat/V6-GTO-EV-Core`  
**Hypotheses**: H20-H29 (EV / Monte Carlo)

**Directive**:
> "Using Claude async credits, build a true statistical solver. Implement a new MCTS (Monte Carlo Tree Search) or CFR (Counterfactual Regret Minimization) engine to replace the heuristic `estimateEV` function (H27)."

**Key Tasks**:
- Research and implement MCTS or CFR algorithm
- Replace heuristic `estimateEV` with rigorous statistical solver
- Implement proper confidence interval calculation
- Add convergence testing and validation
- Document statistical properties and guarantees

**Success Criteria**:
- MCTS/CFR implementation complete
- Statistical guarantees documented
- Performance benchmarks meet targets
- Zero regression on existing EV estimates

---

### CU-04: GTO-Opponent-Models Agent

**Worktree**: `worktrees/V6-GTO-Opponent-Models`  
**Branch**: `feat/V6-GTO-Opponent-Models`  
**Hypotheses**: H30-H36 (Opponent Models)

**Directive**:
> "Using Claude async credits, build a new module for 'Royalty-aware' (H33) and 'Greedy-row' (H32) opponent models that the new MCTS engine can use for simulation."

**Key Tasks**:
- Implement Royalty-aware opponent model (H33)
- Implement Greedy-row opponent model (H32)
- Create opponent model interface/abstraction
- Integrate with MCTS/CFR engine from CU-03
- Add model validation and testing

**Success Criteria**:
- Multiple opponent models implemented
- Models integrate with MCTS/CFR engine
- Model accuracy validated against human play data
- Performance benchmarks documented

---

### CU-05: GTO-Performance Agent

**Worktree**: `worktrees/V6-GTO-Performance`  
**Branch**: `feat/V6-GTO-Performance`  
**Hypotheses**: H37-H42 (Performance Optimization)

**Directive**:
> "Using Claude async credits, refactor the entire `rank5`/`rank3` logic using **Bitboard encoding (H37)**. Create new precomputed lookup tables (H38). This is a deep rewrite for 100x speed."

**Key Tasks**:
- Implement Bitboard encoding for card representation
- Refactor `rank5`/`rank3` logic using bitboards
- Create precomputed lookup tables (H38)
- Optimize enumeration algorithms
- Add performance benchmarks and profiling

**Success Criteria**:
- Bitboard implementation complete
- 100x speed improvement achieved
- Lookup tables precomputed and validated
- Zero regression on correctness

---

### CU-06: GTO-Validation Agent

**Worktree**: `worktrees/V6-GTO-Validation`  
**Branch**: `feat/V6-GTO-Validation`  
**Hypotheses**: H43-H50 (Golden Tests)

**Directive**:
> "Using Claude async credits, build a massive, statistically significant 'Golden Hand' test harness (H47) and property-based fuzzer (H43, H44) to validate the new V6 engine against our '0 regression' mandate."

**Key Tasks**:
- Build Golden Hand test harness (H47)
- Implement property-based fuzzer (H43, H44)
- Create comprehensive test suite
- Add statistical validation framework
- Document test coverage and methodology

**Success Criteria**:
- Golden Hand test harness complete
- Property-based fuzzer operational
- Test coverage > 90%
- Zero regression mandate validated

---

### CU-07: GTO-Product Agent

**Worktree**: `worktrees/V6-GTO-Product`  
**Branch**: `feat/V6-GTO-Product`  
**Hypotheses**: H51-H60 (UX/Explanation) & Product Shells

**Directive**:
> "Using Claude async credits, build the 'Pro-Code Email Mastery' & 'Personal Automation' product shells (from Tab 2). This will be the new monetizable frontend for the V6 engine."

**Key Tasks**:
- Design product shell architecture
- Implement Pro-Code Email Mastery frontend
- Implement Personal Automation frontend
- Integrate with V6 GTO-Ops engine
- Add monetization hooks and analytics

**Success Criteria**:
- Product shells implemented
- Integration with V6 engine complete
- Monetization hooks functional
- UX validated with user testing

---

## CU-08: QA Enforcer (Monitoring)

**Task**: Monitor all 6 worktrees for `CLAUDE.md` violations

**Focus Areas**:
- Broad try/except blocks
- Phantom dependencies
- Code quality standards
- Test coverage requirements
- Documentation completeness

**Reporting**: Daily status reports to Team Bus (#525)

---

## Coordination Protocol

1. **Daily Standup**: Each agent posts status to Team Bus (#525) at start of day
2. **Integration Points**: Agents coordinate via Team Bus for shared interfaces
3. **Merge Strategy**: Feature branches merge to `feat/V6-GTO-Ops` integration branch
4. **Testing**: All agents run tests before committing
5. **Documentation**: All agents document their work in `docs/V6-GTO-Ops/`

---

## Success Metrics

- **Code Quality**: All code passes linting and type checking
- **Test Coverage**: > 90% coverage for all components
- **Performance**: 100x speed improvement achieved
- **Zero Regression**: All existing tests pass
- **Credit Utilization**: 900 credits maximized (150 credits per agent)
- **Timeline**: Complete within 5 days

---

## References

- Hypotheses: H10-H60 (Jules Bot queue)
- Base Architecture: V5.2 from PR #1019
- Claude Async Credits: 900 credits (5 days remaining)
- Team Bus: Issue #525
- CLAUDE.md: Agent contract and SOP

