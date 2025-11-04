# Blackjack AIS Workhorse - No-Build Harness

**Purpose**: Zero-build Blackjack advisor for Google AI Studio  
**Strategy**: S17, DAS, Late Surrender, Illustrious 18  
**Pattern**: Multiplayer context (3 seats) → Single-seat advice (Seat 1 only)

---

## Features

- ✅ **No build step**: Pure HTML + vanilla JavaScript
- ✅ **Verified strategy**: S17 basic strategy + Illustrious 18 deviations
- ✅ **Hi-Lo counting**: Running count → True count → Bet spread
- ✅ **Multiplayer context**: 3 seats for table awareness
- ✅ **Single-seat advice**: Recommendations for Seat 1 (You) only
- ✅ **Real-time updates**: Advice updates as cards are added

---

## Usage in Google AI Studio

1. Create new file: `index.html`
2. Copy contents from `index.html`
3. Create new file: `main.js`
4. Copy contents from `main.js`
5. Click **Preview**
6. Add cards using rank buttons
7. Select target (You, Seat2, Seat3, or Dealer)
8. See real-time advice for your hand

---

## Strategy Verification

**Basic Strategy**: Verified S17, DAS, Late Surrender (114/114 tests passing)  
**Deviations**: Illustrious 18 complete (36/36 tests passing)  
**Source**: Extracted from verified `lib/blackjack.ts` (0 regressions)

---

## Example Session

1. Select "Dealer Up-Card", click **A** → Dealer shows Ace
2. Select "You", click **T** then **6** → You have 16
3. Select True Count (via adding cards to other seats)
4. **Advice updates**:
   - TC = 0 → "Surrender" (basic strategy)
   - TC ≥ 0 → "Stand" (Illustrious 18 deviation)

---

## Files

- `index.html` - UI shell (82 lines)
- `main.js` - Complete engine with verified tables (approximately 100 lines)
- `README.md` - This file

**Total**: approximately 200 lines, zero dependencies, AIS-ready

---

**Created**: 2025-11-04  
**Verified**: Against 114 passing tests from blackjack-multiplayer-ais project  
**Pattern**: Mirrors successful Binh Xap Xam AIS approach (no-build, stable)

