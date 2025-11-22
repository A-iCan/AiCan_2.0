# BXS (Binh Xập Xám) Codebase Overview

## Project Summary
BXS is a closed-face Chinese poker (Binh Xập Xám) game engine with a REST API. It provides card evaluation, hand arrangement analysis, scoring, and expected value (EV) estimation with AI-powered strategic explanations.

**Technology Stack:**
- TypeScript/ES2022
- Express.js (API server)
- Piscina (worker threads)
- Vitest (testing)
- Google Generative AI (Gemini)
- Zod (validation)

**Repository Structure:**
```
DevAge/packages/
├── engine/        (1,766 lines) - Game logic core
├── api/           (1,907 lines) - Express server + services
└── briefing/      - Configuration/profiles
```

---

## Part 1: ENGINE PACKAGE (@bxz/engine)

### 1.1 Core Architecture

**Module Exports (from package.json):**
- `./types` - Type definitions
- `./cards` - Card parsing and utilities
- `./rank5` - 5-card hand evaluation
- `./rank3` - 3-card hand evaluation
- `./specials` - Special hand detection
- `./legality` - Hand arrangement validation
- `./royalties` - Royalty scoring rules
- `./score` - Head-to-head scoring
- `./enumerate` - Arrangement candidate generation
- `./ev` - Expected value calculation
- `./adaptiveBeam` - Search parameter optimization

### 1.2 Type System

**Core Data Types** (`types.ts`):
```typescript
type Suit = 'C'|'D'|'H'|'S'
type Rank = 2|3|4|5|6|7|8|9|10|11|12|13|14
type Card = { r: Rank; s: Suit }

type FiveKind = 'straight_flush' | 'four' | 'full_house' | 'flush' | 
                'straight' | 'trips' | 'two_pair' | 'pair' | 'high'
type ThreeKind = 'trips' | 'pair' | 'high'

interface Arrangement {
  back: Card[]      // 5 cards (strongest hand)
  middle: Card[]    // 5 cards (medium hand)
  front: Card[]     // 3 cards (weakest hand)
}

interface Rules {
  perHandPoint: number
  scoopBonus: number
  royaltiesOnFoul: boolean
  backRoyalty: (k: FiveKind, key: number[]) => number
  midRoyalty: (k: FiveKind, key: number[]) => number
  frontRoyaltyPair: (pairRank: Rank) => number
  frontRoyaltyTrips: (tripRank: Rank) => number
  specials?: Array<{ name: string; payout: number; detector: Function }>
}
```

### 1.3 Hand Evaluation Pipeline

**Stage 1: Card Parsing** (`cards.ts` - 55 lines)
- `parseCard(cs: string): Card` - Validates single card (e.g., "AH")
- `parse13(cards: string[]): Card[]` - Parses 13 cards with duplicate detection
- `generateRandomHand()` - Fisher-Yates shuffle for random hands
- **Tests:** Implicitly tested by conformance suite

**Stage 2: Hand Ranking** 
- `rank5(cs: Card[]): FiveEval` (63 lines) - Evaluates 5-card poker hands
  - Detects: straight flush, four of a kind, full house, flush, straight, trips, two pair, pair, high card
  - Returns `{ kind: FiveKind; key: number[] }`
  - Includes wheel (A-2-3-4-5) logic

- `rank3(cs: Card[]): ThreeEval` (36 lines) - Evaluates 3-card hands
  - Detects: trips, pair, high card
  - `groupRank` field for bridge comparison logic
  - `middleAsFrontClass()` - Special logic for middle vs. front comparison
    - Ignores kickers, compares only class and group rank

**Stage 3: Legality Validation** (`legality.ts` - 32 lines)
- `isLegalArrangement(a: Arrangement): boolean`
- Rules enforced:
  1. Back ≥ Middle (standard 5v5 poker comparison)
  2. Middle ≥ Front (special "3v5 bridge"):
     - If front is trips: middle must be trips with groupRank ≥ front
     - If front is pair: middle must be pair/trips with pair rank ≥ front
     - If front is high: any middle class is valid
  3. Sizes: back=5, middle=5, front=3

**Stage 4: Scoring** (`score.ts` - 86 lines)
- `scoreHeadsUp(my: Arrangement, opp: Arrangement, rules: Rules): ScoreBreakdown`
- **Memoization Cache:**
  - Local LRU cache (500 entries max)
  - Cache key: `${backKey}|${middleKey}|${frontKey}|${rulesId}`
  - Expected improvement: 30-50% reduction in duplicate evaluations
- **Scoring Logic:**
  - Row comparison: `rowPoint()` returns perHandPoint for each win/loss
  - Scoop detection: All 3 rows won = +scoopBonus
  - Royalty calculation: `royaltiesOf()` sums all applicable bonuses
  - Total: `rows + scoop + (myRoyalties - oppRoyalties)`

**Stage 5: Hand Enumeration** (`enumerate.ts` - 60 lines)
- `enumerateArrangements(cards13: Card[], beam?: BeamParams): Arrangement[]`
- Algorithm:
  1. Generate all C(13,5) back combinations (~1287)
  2. Filter by beam parameter `backTopK` (default: all)
  3. For each back, generate C(8,5) middle combinations (~56)
  4. Filter by beam parameter `middleTopK`
  5. Remaining 3 cards = front
  6. Validate legality for each arrangement
- **Beam Search:**
  - Reduces search space for complex hands
  - `backTopK`, `middleTopK` control breadth
  - Default: no filtering (full enumeration)

**Stage 6: Expected Value** (`ev.ts` - 115 lines)
- `estimateEV(my: Arrangement, rules: Rules, samples: Card[][], all52: Card[]): EVResult`
- Monte Carlo simulation:
  1. Pre-calculate remaining deck (all52 minus my cards)
  2. Sample `n` random opponent hands (13 cards each)
  3. Score each matchup
  4. Calculate mean, std dev, 95% CI
  5. Compute scoop probability
  6. Check convergence (CI width < 0.5)
- **T-distribution Statistics:**
  - 95% confidence intervals using t-values
  - Convergence criterion: CI95 width < 0.5

### 1.4 Special Hands (`specials.ts` - 109 lines)

**Detectors Implemented:**
1. `isSixPairs()` - ≥6 pairs across 13 cards
2. `isThreeStraights()` - 5-straight (back) + 5-straight (middle) + 3-straight (front)
   - Uses backtracking with early termination
   - Wheels (A-2-3-4-5) supported
3. `isThreeFlushes()` - 5-flush (back) + 5-flush (middle) + 3-flush (front)
4. `isDragon()` - 13 consecutive cards (2-3-4-5-6-7-8-9-T-J-Q-K-A)

**Scoring:**
- Specials override base scoring
- Precedence: Six Pairs (1) < Three Straights (2) < Three Flushes (3) < Dragon (4)
- Payouts in rules config (e.g., Dragon = 13 points)

### 1.5 Royalties Configuration (`royalties.ts` - 80 lines)

**Rule Sets:**
1. **ClosedFaceBaseline** (standard game)
   - Back: SF=10, 4k=8, FH=6, Flush=4, Straight=2
   - Middle: SF=20, 4k=16, FH=12, Flush=8, Straight=4
   - Front pairs: A=9, K=8, Q=7, J=6, T=5, 9=4, 8=3, 7=2, 6=1
   - Front trips: A=22, K=20, Q=18, J=16, T=14, 9=12, 8=10, 7=9, 6-2=8
   - Special hands: 3 points each (except Dragon=13)

2. **OpenFaceBaseline**
   - Lower thresholds (sequential play variant)
   - Front trips: 2=10 to A=22

3. **ProgressiveRoyalties**
   - Higher multipliers (scoopBonus=6 vs 3)

### 1.6 Adaptive Beam Search (`adaptiveBeam.ts` - 114 lines)

**Hand Complexity Analysis:**
- `adaptiveBeam(cards): BeamParams`
- Strategy:
  - Quads: K=200, 200 (rare, high variance)
  - Trips/3+ pairs: K=80, 80 (standard)
  - Straight flush potential: K=200, 200
  - Low variance (high cards): K=30, 30

- `handComplexity(cards): number` - Score 0-100
  - Pairs: +10 each
  - SF potential: +30
  - Quads: +25
  - Trips: +15

### 1.7 Testing (`6 spec files - 468 lines`)

**Test Suite:**
1. `conformance.spec.ts` (59 lines) - Legality rules
   - Golden tests from game analysis
   - Pair-kicker false-foul detection
   - Trips rank bridging
   - Back/middle/front ordering

2. `benchmark.spec.ts` (191 lines)
   - Enumeration performance
   - Scoring speed
   - EV estimation convergence

3. `specials.spec.ts` (210 lines)
   - Six pairs detection
   - Three straights/flushes
   - Dragon detection
   - Edge cases (wheels, duplicates)

4. `royalties.spec.ts` (189 lines)
   - All royalty tables
   - Profile loading
   - Special hand payouts

5. `ev.spec.ts` (168 lines)
   - Convergence validation
   - Confidence intervals
   - Scoop probability

6. `adaptiveBeam.spec.ts` (146 lines)
   - Beam parameter selection
   - Complexity scoring

---

## Part 2: API PACKAGE (@bxz/api)

### 2.1 Server Architecture

**Express Setup** (`server.ts` - 395 lines)
- Port: 8080 (or `process.env.PORT`)
- Middleware stack:
  1. Rate limiter (100 req/15min per IP)
  2. CORS validation (origin whitelist)
  3. JSON parser
  4. Cache middleware (per endpoint)
  5. Error handler

**Worker Thread Pool** (Piscina)
- File: `worker.ts` (38 lines)
- Max threads: 4
- Min threads: 2
- Used for `/analyze` enumeration (CPU-bound)
- Prevents event loop blocking

### 2.2 Endpoints

#### POST /analyze
**Purpose:** Enumerate legal arrangements for 13 cards

**Request:**
```json
{
  "cards": ["AH", "KH", "QH", "JH", "TH", "9H", "8H", "7H", "6H", "5H", "4H", "3H", "2H"],
  "beam": {
    "backTopK": 80,
    "middleTopK": 80
  }
}
```

**Response:**
```json
{
  "count": 1287,
  "best": { "back": [...], "middle": [...], "front": [...] },
  "legal": true
}
```

**Implementation:**
- Validates cards with Zod
- Parses cards with `parse13()`
- Runs `enumerateArrangements()` in worker thread
- Caches for 30 minutes (500 entry LRU)

#### POST /score
**Purpose:** Score two arrangements head-to-head

**Request:**
```json
{
  "mine": { "back": [...], "middle": [...], "front": [...] },
  "opp": { "back": [...], "middle": [...], "front": [...] },
  "profile": "closed-face"
}
```

**Response:**
```json
{
  "foul": false,
  "rows": { "back": 1, "middle": -1, "front": 0 },
  "scoop": 0,
  "myRoyalties": 5,
  "oppRoyalties": 2,
  "total": 4,
  "cached": false
}
```

**Implementation:**
- ScoreMemoization singleton caches by arrangement
- Loads rule profile (closed-face, open-face, progressive)
- Calls `scoreHeadsUp()`
- Returns cached result if available

#### POST /ev
**Purpose:** Estimate expected value via Monte Carlo

**Request:**
```json
{
  "mine": { "back": [...], "middle": [...], "front": [...] },
  "samples": 1000,
  "profile": "closed-face"
}
```

**Response:**
```json
{
  "mean": 2.45,
  "sd": 1.23,
  "n": 1000,
  "pScoop": 0.35,
  "ci95": [2.07, 2.83],
  "convergence": true
}
```

**Implementation:**
- Pre-calculates deck minus my cards (O(n+m) optimization)
- Generates `n` random opponent samples
- Scores each matchup
- Computes statistics with t-distribution
- Caches for 30 minutes

#### POST /explain
**Purpose:** AI-powered strategic analysis

**Request:**
```json
{
  "arrangement": { "back": [...], "middle": [...], "front": [...] },
  "ev": { "mean": 2.45, "sd": 1.23, "n": 1000, "pScoop": 0.35 },
  "candidateCount": 1287
}
```

**Response:**
```json
{
  "strategicAssessment": "This arrangement balances high scoop probability with strong royalty potential..."
}
```

**Implementation:**
- Rate limited: 20 req/15min per IP (stricter than general)
- Size limit: 64KB max payload
- Uses GeminiService singleton (lazy init)
- Fallback response if API unavailable
- Audit logging with request ID + latency
- JSON sanitization (max 1000 chars)

#### GET /health
**Purpose:** Service health check

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-11-15T...",
  "uptime": 3600,
  "version": "1.0.0"
}
```

**Implementation:**
- Cached for 1 hour
- Minimal processing

#### GET /cache-stats
**Purpose:** Monitor cache hit rates

**Response:**
```json
{
  "health": { "hits": 10, "misses": 2, "hitRate": 83.33, ... },
  "analyze": { ... },
  "score": { ... },
  "ev": { ... },
  "explain": { ... },
  "timestamp": "..."
}
```

### 2.3 Cache System (`cache.ts` - 273 lines)

**LRUCache<T> Implementation:**
- Generic LRU with TTL support
- Key generation: JSON stringify + optional hash
- Access tracking: Array maintains order
- Stats: Hits, misses, hit rate, avg entry hits

**Global Caches:**
| Endpoint | Size | TTL | Rationale |
|----------|------|-----|-----------|
| health | 10 | 1h | Stable response |
| analyze | 500 | 30m | Same hand = same analysis |
| score | 500 | 30m | Same arrangement = same score |
| ev | 500 | 30m | Same hand + rules = same EV |
| explain | 100 | 1h | Heavy LLM compute |

**Middleware:** `cacheMiddleware(cacheName)`
- Intercepts `res.json()`
- Caches successful (2xx) responses
- Serves from cache if available
- Transparent to route handlers

### 2.4 Score Memoization (`score-memoization.ts` - 119 lines)

**Singleton Pattern:**
- Single instance per process
- Lazy initialization in `/score` endpoint

**Caching Strategy:**
- Input: `Arrangement` (13 cards)
- Key: Sorted card strings (order-independent)
- Output: Score number
- LRU: 500 entries, 30 min TTL

**Stats Tracking:**
- Hits/misses
- Hit rate %
- Evaluation count

### 2.5 Gemini Service (`gemini-service.ts` - 100 lines)

**Singleton with Lazy Init:**
- Instance created on first `/explain` request
- API key from `GEMINI_API_KEY` env var
- Model: `gemini-1.5-pro-latest`
- Response format: JSON with schema

**Schema:**
```json
{
  "type": "object",
  "properties": {
    "strategicAssessment": {
      "type": "string",
      "description": "2-3 sentence analysis"
    }
  },
  "required": ["strategicAssessment"]
}
```

**Fallback:** If API unavailable, returns deterministic text:
```
"Arrangement selected from N candidates. EV: X.XX (±Y.YY). Scoop probability: Z.Z%."
```

### 2.6 Worker Thread Pool (`worker.ts`)

**Export:** `analyzeWorker(task: AnalyzeTask): AnalyzeResult`

**Task:**
```typescript
interface AnalyzeTask {
  cards: Card[]
  beam?: { backTopK?: number; middleTopK?: number }
}
```

**Result:**
```typescript
interface AnalyzeResult {
  count: number
  best: Arrangement
  legal: boolean
}
```

**Implementation:**
- Calls `enumerateArrangements()`
- Throws `NO_LEGAL_ARRANGEMENTS` if 0 candidates
- Selects best by lexicographic royalty proxy (TODO: proper scoring)
- Note: Beam params ignored for backward compatibility

### 2.7 Testing (`4 spec files - 778 lines`)

**Test Coverage:**

1. **caching.spec.ts** (417 lines)
   - LRU eviction policy
   - TTL expiration
   - Cache statistics
   - Middleware integration
   - Performance benchmarks

2. **build.spec.ts** (95 lines)
   - Compilation validation
   - Type checking
   - Import resolution

3. **health.spec.ts** (161 lines)
   - Endpoint responses
   - Status codes
   - Header validation

4. **vercel-routing.spec.ts** (309 lines)
   - API routing
   - Request validation
   - Error handling
   - Edge cases

---

## Part 3: Dependencies & Coupling

### 3.1 Engine Dependencies
- **Internal:** None (self-contained)
- **External:** None (TypeScript stdlib only)
- **Testing:** Vitest

### 3.2 API Dependencies
- **Engine:** `@bxz/engine/*` (workspace dependency)
- **External:**
  - `express` - HTTP server
  - `cors` - Cross-origin handling
  - `zod` - Validation
  - `piscina` - Worker threads
  - `@google/generative-ai` - LLM API
  - `express-rate-limit` - Rate limiting

### 3.3 Dependency Graph

```
server.ts
├── express setup
├── rate limiter
├── CORS config
├── worker pool (Piscina)
│   └── worker.ts → enumerate → legality → rank5/rank3
├── routes:
│   ├── /analyze → worker pool
│   ├── /score → engine/score + ScoreMemoization + rules
│   ├── /ev → engine/ev + engine/score
│   ├── /explain → GeminiService + formatting
│   └── /health → no-op
└── caching middleware
    └── cache.ts (LRUCache)
```

### 3.4 Coupling Analysis

**Tight Coupling (by design):**
- Server ↔ Cache middleware (middleware pattern)
- Endpoints ↔ Validation schemas (Zod)
- /score ↔ ScoreMemoization (singleton)
- /explain ↔ GeminiService (singleton)

**Loose Coupling:**
- Worker pool ↔ Main thread (message passing)
- Engine ↔ API (clean exports)
- Rules loading (configuration-driven)

---

## Part 4: Code Patterns & Architecture

### 4.1 Design Patterns

**1. Singleton Pattern**
- `ScoreMemoization.getInstance()`
- `GeminiService.getInstance()`
- Lazy initialization
- Per-process state

**2. Middleware Pattern**
- `cacheMiddleware()` factory
- Request/response wrapping
- Composable chain

**3. Strategy Pattern**
- `Rules` interface (pluggable scoring)
- `ClosedFaceBaseline`, `OpenFaceBaseline`, `ProgressiveRoyalties`
- Runtime selection via profile

**4. Worker Thread Pattern**
- CPU-bound enumeration offloaded
- Piscina message passing
- Thread pool management

**5. LRU Cache Pattern**
- Bounded memory usage
- FIFO eviction when full
- TTL-based expiration

### 4.2 Error Handling

**Validation:**
- Zod schemas at endpoint boundaries
- Returns 400 with validation details on error
- Prevents invalid data reaching business logic

**Card Parsing:**
- Throws on invalid rank/suit
- Detects duplicate cards
- Requires exactly 13 cards

**Legality:**
- Returns false (not exception) for illegal arrangements
- Callers check result

**Scoring:**
- NO_LEGAL_ARRANGEMENTS exception (recoverable)
- Re-throws unexpected errors to global handler

**Global Error Handler:**
- Catches all unhandled errors
- Returns 500 INTERNAL_ERROR
- Logs error details

### 4.3 Performance Optimizations

| Optimization | Component | Expected Gain | Status |
|--------------|-----------|--------------|--------|
| Hand eval cache | score.ts | 30-50% for duplicates | Implemented |
| Score memoization | score-memoization.ts | 30-50% | Implemented |
| LRU response cache | cache.ts | 2-5ms vs 50-500ms | Implemented |
| Worker threads | worker.ts | Prevents blocking | Implemented |
| Adaptive beam | adaptiveBeam.ts | Breadth-first pruning | Implemented |
| Pre-calculate deck | ev.ts | O(n*m) → O(n+m) | Implemented |
| Lazy init GeminiService | gemini-service.ts | 5-10ms savings | Implemented |

### 4.4 Configuration Management

**Rule Profiles:**
- Located in `engine/src/profiles/*.json`
- Schema validation: `engine/src/profiles/schema/royalties.schema.json`
- Loading function: `loadProfile(name?)` (imported from engine)

**Environment Variables:**
- `PORT` - Server port (default: 8080)
- `NODE_ENV` - development/production
- `ALLOWED_ORIGINS` - CORS whitelist
- `GEMINI_API_KEY` - AI API key

---

## Part 5: File Organization & Responsibilities

### Engine Source Files
```
engine/src/
├── types.ts                 - 41 lines  - Core type definitions
├── cards.ts                 - 55 lines  - Card parsing & utilities
├── rank5.ts                 - 63 lines  - 5-card evaluation
├── rank3.ts                 - 36 lines  - 3-card evaluation
├── legality.ts              - 32 lines  - Arrangement validation
├── score.ts                 - 86 lines  - Head-to-head scoring + memoization
├── enumerate.ts             - 60 lines  - Arrangement generation
├── ev.ts                    - 115 lines - EV estimation & statistics
├── specials.ts              - 109 lines - Special hand detection
├── royalties.ts             - 80 lines  - Scoring rules & profiles
├── adaptiveBeam.ts          - 114 lines - Search param optimization
├── index.ts                 - 12 lines  - Main export
├── profiles/*.json          - Rule configurations
└── *.spec.ts                - 468 lines - Tests
```

### API Source Files
```
api/src/
├── server.ts                - 395 lines - Express setup + routes
├── worker.ts                - 38 lines  - Worker thread implementation
├── cache.ts                 - 273 lines - LRU cache implementation
├── score-memoization.ts     - 119 lines - Memoization singleton
├── gemini-service.ts        - 100 lines - LLM service wrapper
└── *.spec.ts                - 778 lines - Tests
```

---

## Part 6: Test Coverage & Patterns

### Testing Framework
- **Runner:** Vitest
- **Assertion:** `expect()`
- **Utilities:** `describe()`, `it()`, `beforeEach()`, `vi.mock()`

### Test Categories

**Unit Tests (Engine):**
- Hand evaluation correctness
- Legality rule enforcement
- Scoring logic
- Special hand detection
- Royalty calculation

**Unit Tests (API):**
- Cache eviction
- TTL expiration
- Middleware behavior
- Request validation
- Error responses

**Integration Tests:**
- Full enumeration + scoring pipeline
- Worker thread execution
- Caching across requests
- Rule profile loading

**Performance Tests:**
- Benchmark enumeration speed
- Cache hit rate validation
- EV convergence

---

## Part 7: Improvement Opportunities

### High Priority

1. **Beam Search Refinement**
   - Current: Lexicographic royalty proxy
   - Needed: Proper EV-based selection (TODO in worker.ts)
   - Impact: Better arrangement ranking

2. **Worker Thread Optimization**
   - Current: 4 max threads, 2 min
   - Opportunity: CPU-aware auto-tuning
   - Impact: Better resource utilization

3. **Cache Key Hashing**
   - Current: JSON stringify for large inputs
   - Improvement: SHA256 hashing (commented in cache.ts)
   - Impact: Faster lookups

4. **Profile Loading**
   - Current: `loadProfile()` imported from engine
   - Improvement: Validate with JSON schema at load time
   - Impact: Runtime safety

### Medium Priority

5. **Error Recovery**
   - Fallback arrangements for invalid configs
   - Graceful degradation in LLM failure modes

6. **Observability**
   - Structured logging (request ID tracking)
   - Performance metrics (timing buckets)
   - Cache analytics dashboard

7. **Concurrency Limits**
   - Queue pending /explain requests
   - Prevent LLM API overload

### Low Priority

8. **Documentation**
   - API schema (OpenAPI/Swagger)
   - Algorithm deep-dive
   - Deployment guide

9. **Refactoring**
   - Extract rule validation into shared module
   - Consolidate error types
   - Type-safe logging

10. **Features**
    - Batch analysis endpoint
    - Hand history replays
    - Training mode (hints)

---

## Part 8: Key Metrics & Assumptions

### Performance Baselines
- Enumeration: ~10-50ms (13 cards)
- Scoring: ~1-2ms per matchup
- EV estimation: ~100-500ms (1000 samples)
- LLM explanation: ~2-5s
- Cache hit: 2-5ms
- Cache miss: Same as uncached

### Hypothesis Testing Framework

**H0 (Null):** Optimization provides < 10% improvement
**H1 (Alternative):** Optimization provides ≥ 10% improvement

**Current Hypotheses:**
- H1: Memoization reduces scoring time by 30-50%
- H2: Adaptive beam reduces enumeration time by 20-40%
- H3: LRU cache improves response time by 30-50% for repeated hands
- H4: Gemini singleton saves 5-10ms per request

### Validation Approach
- Sample size: n ≥ 30
- Statistical test: t-test or Mann-Whitney U
- Significance level: p < 0.05

---

## Part 9: Summary Statistics

| Metric | Value |
|--------|-------|
| Total lines (engine) | 1,766 |
| Total lines (api) | 1,907 |
| Test files | 10 |
| Test lines | 1,246 |
| Core modules (engine) | 11 |
| API endpoints | 6 |
| Rule profiles | 3+ |
| External dependencies | 7 |
| Performance optimizations | 7 |

---

## Conclusion

The BXS codebase is a well-structured, modular game engine with clear separation of concerns:

1. **Engine** - Pure game logic (no I/O, no dependencies)
2. **API** - HTTP interface with caching and optimization
3. **Configuration** - Pluggable rule sets and profiles

Key strengths:
- Type-safe (TypeScript strict mode)
- Performance-conscious (multiple caching layers)
- Testable (clear module boundaries)
- Extensible (strategy pattern for rules)

Areas for improvement:
- Better selection algorithm in worker thread
- Enhanced observability and metrics
- Documentation of assumptions
- Validation of rule profiles

The codebase is production-ready for closed-face Chinese poker game analysis with room for optimization in AI integration and search strategies.
