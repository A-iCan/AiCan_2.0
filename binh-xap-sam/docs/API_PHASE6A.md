# Phase 6A Optimal DP Solver API Documentation

## Overview

The Phase 6A Optimal DP Solver replaces the greedy algorithm with EV-based global optimization, implementing Monte Carlo simulation for Expected Value estimation.

**Goal:** Improve BSX ROI from -87.42% to -65% (22pp improvement)

## Endpoint

### POST `/api/arrange`

Optimize card arrangement using Phase 6A optimal DP solver.

#### Request Body

```json
{
  "cards": [
    { "suit": "♠", "rank": "A" },
    { "suit": "♠", "rank": "K" },
    // ... exactly 13 cards
  ],
  "config": {
    "numSimulations": 10000,    // Optional: Monte Carlo simulations (default: 10000)
    "opponentCount": 3,          // Optional: Number of opponents (default: 3)
    "timeBudgetMs": 2000         // Optional: Max time in ms (default: 2000)
  }
}
```

#### Response

```json
{
  "success": true,
  "result": {
    "arrangement": {
      "front": { "cards": [...] },   // 3 cards
      "middle": { "cards": [...] },  // 5 cards
      "back": { "cards": [...] }     // 5 cards
    },
    "ev": 1.23,                      // Expected Value
    "scoopProbability": 0.15,        // Probability of scooping all opponents
    "foulProbability": 0.0,          // Probability of foul arrangement
    "shouldSurrender": false,        // Whether to surrender this hand
    "surrenderReason": null,         // Reason for surrender (if applicable)
    "confidence": 0.95,              // Confidence in EV calculation (0-1)
    "method": "ev-optimization",      // Method used: "gto-heuristic" | "ev-optimization" | "hybrid"
    "stats": {
      "suitDistribution": [...],     // Suit distribution analysis
      "pairFrequencies": [...],      // Pair frequency analysis
      "handStrengthPercentile": 0.65 // Hand strength percentile (0-1)
    }
  },
  "performance": {
    "durationMs": 1850,              // Actual duration in milliseconds
    "withinBudget": true              // Whether within time budget
  }
}
```

#### Error Responses

**400 Bad Request**
```json
{
  "error": "Must provide exactly 13 cards",
  "received": 12
}
```

**400 Bad Request**
```json
{
  "error": "Invalid card format. Cards must have suit and rank."
}
```

**500 Internal Server Error**
```json
{
  "error": "Failed to optimize arrangement",
  "message": "Error details..."
}
```

## Features

### 1. EV-Based Optimization
- Replaces greedy algorithm with global EV optimization
- Monte Carlo simulation (default: 10,000 simulations)
- 1-6 scoring system (1 unit per hand won, 3-unit scoop bonus)
- Foul penalty included (-18 units in 4-player game)

### 2. GTO Heuristics
- **5-Pair Rule:** Automatically applies optimal 5-pair setting
- **Surrender Threshold:** Recommends surrender for bottom 6.7% of hands
- **Hand Strength Percentile:** Ranks hand strength vs. statistical baseline

### 3. Statistical Probability Calculations
- Suit distribution analysis
- Pair frequency calculations
- Hand strength percentile ranking

### 4. Foul Avoidance Primacy
- Catastrophic penalty enforcement (-18 units)
- Strength hierarchy validation (Back ≥ Middle ≥ Front)
- Automatic non-foul arrangement search

## Performance

- **Time Budget:** 2 seconds default (configurable)
- **Arrangement Limit:** Max 200 arrangements evaluated (performance optimization)
- **Simulation Count:** Configurable (default: 10,000)

## Example Usage

```bash
curl -X POST http://localhost:3000/api/arrange \
  -H "Content-Type: application/json" \
  -d '{
    "cards": [
      {"suit": "♠", "rank": "A"},
      {"suit": "♠", "rank": "K"},
      {"suit": "♠", "rank": "Q"},
      {"suit": "♠", "rank": "J"},
      {"suit": "♠", "rank": "10"},
      {"suit": "♥", "rank": "A"},
      {"suit": "♥", "rank": "K"},
      {"suit": "♦", "rank": "A"},
      {"suit": "♦", "rank": "K"},
      {"suit": "♣", "rank": "A"},
      {"suit": "♣", "rank": "K"},
      {"suit": "♣", "rank": "Q"},
      {"suit": "♣", "rank": "J"}
    ],
    "config": {
      "numSimulations": 5000,
      "opponentCount": 3,
      "timeBudgetMs": 1500
    }
  }'
```

## Implementation Notes

### Critical Fixes Applied
1. **Opponent Card Exclusion:** Opponents are simulated from remaining deck (39 cards), not full deck
2. **Card Comparison:** Fixed `includes()` bug - now uses proper suit/rank comparison
3. **Performance Optimization:** Limited arrangements from 72,072 to 200 (top combinations by strength)

### Algorithm Selection
- **5-Pair Hands:** Uses GTO heuristic first, then compares with EV optimization
- **Other Hands:** Uses EV optimization with Monte Carlo simulation
- **Hybrid Mode:** Combines both methods and selects best result

### Surrender Logic
- Surrenders if scoop probability < 10%
- Surrenders if hand strength percentile < 6.7%
- Does NOT surrender if scoop probability ≥ 40%

## Status

✅ **Phase 6A Complete:** Core implementation ready for testing
✅ **Critical Bugs Fixed:** Opponent exclusion, card comparison, performance
⏳ **Next:** Task 2 (Opponent Detection System), Task 3 (Kelly Criterion)

