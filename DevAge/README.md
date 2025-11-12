# Binh Xập Xám (Closed-Face Chinese Poker) — Game-First Refactor

This repository implements a **game-first**, deterministic rules engine for Binh Xập Xám (Closed-Face Chinese Poker). Math/statistics and AI become **explanatory layers** that never override rules.

## Architecture

- **packages/engine**: Pure rules + scoring + EV (no I/O)
- **packages/api**: Express/Cloud Run service
- **packages/web**: UI (React/Next or Vite)

## Quick Start

### Engine Package

```bash
cd packages/engine
npm install
```

### API Package

```bash
cd packages/api
npm install
npm run dev
```

The API runs on `http://localhost:8080`.

## Key Principles

1. **Single Source of Truth (SSOT)** for rules: one legality checker and one scoring function
2. **Bridge rule correctness**: Front (3) vs Middle (5) compares **class → group rank only** (no cross-size kickers)
3. **Foul-first, symmetric scoring**: handle fouls before any row comparisons
4. **Deterministic candidates**: enumerate/beam legal Back/Middle/Front
5. **EV is analysis, not selection**: Monte-Carlo sits on top of the same scoring

## Migration Plan

1. ✅ Land **engine** package first; wire all validators to SSOT legality
2. ✅ Replace heuristic selection with **enumerate+beam**; LLM removed from decision path
3. ⏳ Swap scoring everywhere to **scoreHeadsUp**; publish chosen **profile**
4. ⏳ Ship UI with **Best Play** default and EV optional
5. ⏳ Add conformance tests to CI; show a "Rules ✅" badge in UI
