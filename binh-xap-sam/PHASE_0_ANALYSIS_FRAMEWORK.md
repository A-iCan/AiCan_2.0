# Binh Xap Sam AI Analysis Framework - Phase 0

**Project:** Binh Xap Sam (Vietnamese Card Game) - AI Advisor
**Game:** Thirteen (13 Cards, 3-Player Competitive)
**Analysis Date:** 2025-11-04
**Status:** Phase 0 - Foundation Analysis

## Game Overview

**Binh Xap Sam** (Tiến Lên / Thirteen) is a Vietnamese card game where players arrange 13 cards into three hands:
1. **Front Hand (Mẽ):** Strongest hand (3 cards)
2. **Middle Hand (Giữa):** Medium hand (5 cards)
3. **Back Hand (Sau):** Weakest hand (5 cards)

### Game Rules & Mechanics

**Hand Ranking:**
- High Card → Pair → Three of a Kind
- Straight (5 cards minimum)
- Flush (5 cards same suit)
- Full House (3 of a kind + Pair)
- Poker/Straight Flush

**Hand Validity:**
- Back hand must be ≥ Middle hand ≥ Front hand
- Violation = automatic loss

**Scoring:**
- Win all 3 hands = maximum points
- Win 2/3 = moderate points
- Win 1/3 = low points
- Lose = negative points

### AI Optimization Problem

**Core Challenge:** Arrange 13 cards into 3 hands to maximize win probability given:
- Unknown opponent hands (probabilistic modeling)
- Hand strength trade-offs (5+5+3 vs other splits)
- Card distribution constraints (hand validity rules)

## Phase 0 Analysis Objectives

### 1. Game State Modeling
- [ ] Card representation (54 cards: 2 jokers + 2 full decks)
- [ ] Hand strength evaluation function
- [ ] Win probability calculation for each hand arrangement
- [ ] Constraint validation (back ≥ middle ≥ front)

### 2. AI Strategy Analysis
- [ ] Baseline random arrangement strategy
- [ ] Greedy optimization (assign strongest cards first)
- [ ] Hand balancing heuristics
- [ ] Opponent modeling (hand strength inference)

### 3. Statistical Analysis
- [ ] Win rate distribution by arrangement strategy
- [ ] Hand strength distribution (probability density)
- [ ] Sensitivity analysis (which positions matter most?)
- [ ] Expected value calculation per strategy

### 4. Unit Test Framework
- [ ] Hand strength calculation tests
- [ ] Constraint validation tests
- [ ] Hand ranking comparison tests
- [ ] Arrangement permutation tests

### 5. Integration Test Framework
- [ ] End-to-end game simulation (1000+ games)
- [ ] Strategy comparison (random vs optimized)
- [ ] Google Gemini API integration tests
- [ ] UI/Camera integration tests (screen capture)

## Success Criteria (Gates)

**Gate 1.0:** Hand Strength Calculation Accuracy
- Hand ranking accuracy ≥ 99%
- Comparison logic correct for all hand types
- Edge cases handled (straights, flushes, wild cards)

**Gate 2.0:** Arrangement Optimization
- Optimal arrangements found ≥ 90% of time
- Win rate improvement vs random ≥ 15%
- Constraint violations = 0%

**Gate 3.0:** Opponent Modeling
- Win prediction accuracy ≥ 75%
- Hand strength inference error ≤ 2 levels
- Probability distributions calibrated

**Gate 4.0:** AI Advisor Quality
- Recommendation accuracy ≥ 80%
- Google Gemini integration ≥ 95% uptime
- Camera/image processing latency ≤ 2s

**Gate 5.0:** Scalability
- Sim 10,000 games in < 30s
- No memory leaks (sustained operation)
- Multi-player coordination ≤ 1s latency

## Phase 0 Deliverables

### Code Components
1. `GameEngine.ts` - Core game logic and simulation
2. `HandEvaluator.ts` - Hand strength and ranking
3. `ArrangementOptimizer.ts` - Card arrangement strategies
4. `SimulationEngine.ts` - 1000+ hand game simulation
5. `GeminiAdapter.ts` - Google Gemini API integration
6. `ImageProcessor.ts` - Card detection from camera/screen

### Test Suites
1. `unit-tests.ts` - Hand strength, ranking, constraints
2. `integration-tests.ts` - End-to-end game flow
3. `performance-tests.ts` - Simulation speed benchmarks
4. `gemini-integration-tests.ts` - API reliability

### Analysis Documents
1. Hand ranking reference chart
2. Optimal arrangement database (sample)
3. Strategy comparison report
4. Performance baseline metrics
5. Recommendations for Phase 1

## Timeline

- **T+0-2h:** Game engine implementation
- **T+2-4h:** Hand evaluator and optimization logic
- **T+4-6h:** Simulation framework and testing
- **T+6-8h:** Gemini integration and tuning
- **T+8-10h:** Phase 0 completion and report generation

## Next Steps (Phase 1)

If Phase 0 gates pass:
1. **AI Trainer:** Use simulation results to train neural network
2. **Multi-Player:** Add support for 3-player competitive dynamics
3. **Blind Card Estimation:** Probability-based inference of hidden cards
4. **Tournament Mode:** Multi-round scoring and ranking

## Notes

This framework mirrors the Blackjack project approach:
- Scientific hypothesis testing
- Rapid iteration with Jules API
- Gate-based validation
- NNP scoring for decision making
- Zero-regression guardrails

Project is leveraging Google Gemini API for intelligent card arrangement advice and visual card detection from camera/screen captures.

---

**Ready for Phase 0 execution via Jules API (20+ parallel validation tasks)**
