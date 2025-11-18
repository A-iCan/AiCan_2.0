# BXS Architecture Diagrams & Flows

## 1. System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        BXS Game Engine System                    │
└─────────────────────────────────────────────────────────────────┘

┌──────────────────────┐
│   Express API Server │  (API Package)
│   :8080              │
├──────────────────────┤
│ ┌────────────────────┐ │
│ │ 6 REST Endpoints   │ │
│ │ - /analyze         │ │
│ │ - /score           │ │
│ │ - /ev              │ │
│ │ - /explain         │ │
│ │ - /health          │ │
│ │ - /cache-stats     │ │
│ └────────────────────┘ │
└──────────────────────┘
         │
    ┌────┴────────────────────┐
    │                         │
┌───┴──────────────────┐  ┌──┴──────────────────┐
│  Worker Thread Pool  │  │  Service Singletons │
│  (Piscina)           │  │                      │
│  - 4 max / 2 min     │  │ ┌──────────────────┐ │
│  └──────────────┘    │  │ │ScoreMemoization  │ │
│      ↓               │  │ │LRU Cache (500)   │ │
│  worker.ts           │  │ └──────────────────┘ │
│  analyzeWorker()     │  │ ┌──────────────────┐ │
│                      │  │ │GeminiService     │ │
│                      │  │ │Lazy-loaded       │ │
│                      │  │ └──────────────────┘ │
└──────────────────────┘  └──────────────────────┘
         │                        │
         │                        │
    ┌────┴────────────────────────┴──┐
    │                               │
┌───┴───────────────────────────────┴───┐
│      @bxz/engine (Game Logic)          │
│  (Pure TypeScript, No Dependencies)    │
├─────────────────────────────────────────┤
│                                         │
│  ┌────────────────────────────────┐   │
│  │  Card Parsing & Utilities       │   │
│  │  - parseCard(), parse13()       │   │
│  │  - generateRandomHand()         │   │
│  └────────────────────────────────┘   │
│                                         │
│  ┌────────────────────────────────┐   │
│  │  Hand Evaluation Pipeline       │   │
│  │  - rank5() [5-card poker]       │   │
│  │  - rank3() [3-card hands]       │   │
│  │  - isLegalArrangement()         │   │
│  │  - scoreHeadsUp() [memoized]    │   │
│  └────────────────────────────────┘   │
│                                         │
│  ┌────────────────────────────────┐   │
│  │  Search & Analysis              │   │
│  │  - enumerateArrangements()      │   │
│  │  - estimateEV() [Monte Carlo]   │   │
│  │  - adaptiveBeam()               │   │
│  └────────────────────────────────┘   │
│                                         │
│  ┌────────────────────────────────┐   │
│  │  Special Hands & Rules          │   │
│  │  - isSixPairs()                 │   │
│  │  - isThreeStraights()           │   │
│  │  - isThreeFlushes()             │   │
│  │  - isDragon()                   │   │
│  │  - Royalty profiles             │   │
│  └────────────────────────────────┘   │
│                                         │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────┐
│      Global Cache System                │
├─────────────────────────────────────────┤
│                                         │
│  LRU Caches with TTL:                  │
│  ┌────────────────────────────────┐   │
│  │ health    (10 entries, 1h TTL) │   │
│  │ analyze   (500 entries, 30m)   │   │
│  │ score     (500 entries, 30m)   │   │
│  │ ev        (500 entries, 30m)   │   │
│  │ explain   (100 entries, 1h)    │   │
│  └────────────────────────────────┘   │
│                                         │
└─────────────────────────────────────────┘
```

---

## 2. Hand Evaluation Pipeline

```
                    13-Card Hand Input
                           │
                    ┌──────┴──────┐
                    │             │
              [Valid?]      [Parse13()]
                    │             │
                   No             │
                    │             Yes
                    │             │
              (400 Error)         │
                                  ▼
                         Card Objects Array
                         { r: Rank, s: Suit }
                                  │
                    ┌─────────────┴──────────────┐
                    │                            │
            [Legal Check]           [Enumeration Needed?]
            isLegalArrangement()                │
                    │                           │
                    │           ┌───────────────┴──────────┐
                    │           │                          │
               [Single Hand]  [Generate All]      [Apply Beam]
                    │           │                 adaptiveBeam()
                    │           │                 ↓
                    │      ┌────┴──────┐    K=200: Quads/SF
                    │      │           │    K=80:  Trips/Pairs
                    │      ▼           │    K=30:  High cards
                    │   enumerate      │
                    │   Arrangements   │
                    │   ()             │
                    │                  │
                    ├──────────────────┘
                    │
                    ▼
              Arrangement(s)
            { back, middle, front }
                    │
                    ▼
            ┌──────────────────┐
            │  Hand Ranking    │
            │  rank5() + rank3()
            └──────────────────┘
                    │
                    ▼
        ┌─────────────────────────┐
        │ Poker Hand Classification │
        │ SF, 4K, FH, Fl, St, Tr  │
        │ 2P, Pa, Hi               │
        └─────────────────────────┘
                    │
                    ▼
        ┌─────────────────────────┐
        │  Legality Bridge Check   │
        │                          │
        │ Back ≥ Middle ≥ Front   │
        │ (3-level hierarchy)      │
        └─────────────────────────┘
                    │
                    ├─ Valid ──────────┐
                    │                  │
                    │                  ▼
                  Invalid         Add to Results
                    │
                    ▼
               (Discard)
```

---

## 3. Scoring Flow

```
          Two Arrangements
          (mine, opponent)
                 │
                 ▼
        ┌────────────────────┐
        │ Check Memoization   │
        │ Cache               │
        └────────────────────┘
             │        │
        [HIT]│        │[MISS]
             │        │
             │        ▼
             │    ┌─────────────────────┐
             │    │ Validate Legality   │
             │    │                     │
             │    │ if both illegal: 0  │
             │    │ if one illegal:     │
             │    │   - Scoop: ±1       │
             │    │   - Royalties: apply│
             │    │ if both legal:      │
             │    │   go to row compare │
             │    └─────────────────────┘
             │            │
             │            ▼
             │    ┌──────────────────────┐
             │    │ Compare Each Row     │
             │    │                      │
             │    │ Back:   rank5 vs rank5
             │    │ Middle: rank5 vs rank5
             │    │ Front:  rank3 vs rank3
             │    │ Result: +1, -1, or 0
             │    └──────────────────────┘
             │            │
             │            ▼
             │    ┌──────────────────────┐
             │    │ Check Scoop          │
             │    │                      │
             │    │ All wins = +scoop    │
             │    │ All losses = -scoop  │
             │    │ Mixed = no scoop     │
             │    └──────────────────────┘
             │            │
             │            ▼
             │    ┌──────────────────────┐
             │    │ Calculate Royalties  │
             │    │                      │
             │    │ Back special: SF, 4K │
             │    │ Mid special: SF, FH  │
             │    │ Front: Pairs, Trips  │
             │    └──────────────────────┘
             │            │
             │            ▼
             │    ┌──────────────────────┐
             │    │ Calculate Total      │
             │    │                      │
             │    │ = rows + scoop +     │
             │    │   myRoyalties -      │
             │    │   oppRoyalties       │
             │    └──────────────────────┘
             │            │
             └────────────┼──────┐
                          │      │
                    ┌─────┴──────┴──┐
                    │               │
                    ▼               ▼
              Memoize Result   Return Score
              (LRU cache)      Breakdown
                    │               │
                    └───────┬───────┘
                            │
                            ▼
                    ScoreBreakdown {
                      foul: boolean
                      rows: {back, middle, front}
                      scoop: 1|-1|0
                      myRoyalties: number
                      oppRoyalties: number
                      total: number
                    }
```

---

## 4. API Request Flow

```
                    HTTP Request
                           │
                           ▼
                    ┌──────────────────┐
                    │ Rate Limiter     │
                    │ (100/15min)      │
                    └──────────────────┘
                      │           │
                   [Pass]        [Reject]
                      │           │
                      │           ▼
                      │    (429 Too Many)
                      │
                      ▼
                ┌──────────────────┐
                │ CORS Check       │
                │ (Origin validate)│
                └──────────────────┘
                      │           │
                   [Allow]       [Deny]
                      │           │
                      │           ▼
                      │    (403 Forbidden)
                      │
                      ▼
                ┌──────────────────┐
                │ Parse JSON Body  │
                │ express.json()   │
                └──────────────────┘
                           │
                           ▼
                ┌──────────────────────────────────────────┐
                │  Which Endpoint?                         │
                └──────────────────────────────────────────┘
                │      │       │       │       │       │
       ┌────────┘      │       │       │       │       │
       │                │       │       │       │       │
   [/analyze]       [/score]  [/ev]  [/explain] [/health] [/cache-stats]
       │                │       │       │       │       │
       ▼                ▼       ▼       ▼       ▼       ▼
   ┌─────────┐  ┌──────────┐ ┌────┐ ┌─────┐ ┌──────┐ ┌─────┐
   │ Validate│  │ Validate │ │Val │ │ Val │ │ No   │ │ Get │
   │ Schema  │  │ Schema   │ │ide │ │ idate  │Params│ │Cache│
   │(Zod)    │  │(Zod)     │ │nate│ │      │      │ │Stats│
   └────┬────┘  └────┬─────┘ └─┬──┘ └──┬──┘ └──────┘ └──┬──┘
        │             │        │      │                │
        ├─ Error ─────┼────────┼──────┼────────┐       │
        │             │        │      │        │       │
        │             │        │      │       (400)    │
        │             │        │      │        │       │
       (400)          │        │      │        │      (200)
        │             │        │      │        │        ▲
        │             │        │      │        │        │
        │             ▼        ▼      ▼        │        │
        │         [Try Cache] (Already covered above)  │
        │             │        │      │        │       │
        │         ┌───┼────────┼──────┘        │       │
        │         │   │        │              │       │
        │         │  [HIT]    [HIT]   [HIT]   │       │
        │         │   │        │      │        │       │
        │         │   └────────┼──┬───┘        │       │
        │         │            │  │            │       │
        │        [MISS]         ▼  ▼            │       │
        │         │        ┌─────────┐         │       │
        │         │        │Return   │         │       │
        │         │        │Cached   │─────────┼──────┤
        │         │        │(200 OK) │         │      │
        │         │        └─────────┘         │      │
        │         │                            │      │
        │         ▼                            │      │
        │    ┌──────────────────────┐         │      │
        │    │ Process Request       │         │      │
        │    │ (Call Engine Logic)   │         │      │
        │    │                       │         │      │
        │    │ /analyze → Worker     │         │      │
        │    │ /score → scoreHeadsUp │         │      │
        │    │ /ev → estimateEV      │         │      │
        │    │ /explain → Gemini API │         │      │
        │    └──────────┬────────────┘         │      │
        │               │                      │      │
        │               ▼                      │      │
        │         ┌──────────────┐            │      │
        │         │ Cache Result │            │      │
        │         │ (if 2xx)     │            │      │
        │         └──────┬───────┘            │      │
        │                │                    │      │
        └────────────────┼────────────────────┘      │
                         │                           │
                         ▼                           │
                   ┌──────────────┐                  │
                   │ Add to Response                │
                   │ (cached: T/F)│                 │
                   └──────┬───────┘                  │
                          │                         │
                          └──────────────┬──────────┘
                                       │
                                       ▼
                              ┌──────────────────┐
                              │ Error Handler?   │
                              └──────────────────┘
                                   │        │
                               [No]│        │[Yes]
                                   │        │
                                   │        ▼
                                   │    (500 Error)
                                   │        │
                                   │        ▼
                                   │   Log & Return
                                   │
                                   ▼
                          Return 200 + Body
```

---

## 5. Caching Architecture

```
              Incoming Request
                    │
                    ▼
        ┌───────────────────────────┐
        │ cacheMiddleware(name)     │
        │ (Express middleware)      │
        └───────────┬───────────────┘
                    │
        ┌───────────┴───────────┐
        │                       │
    ┌───┴────┐          ┌───────┴───┐
    │Generate │          │Intercept  │
    │Key from │          │res.json() │
    │Input    │          │(wrap it)  │
    └────┬────┘          └─────┬─────┘
         │                     │
         ▼                     │
    ┌─────────────┐           │
    │ Check Cache │           │
    │ LRUCache.   │           │
    │ get(key)    │           │
    └────┬────────┘           │
         │                    │
    ┌────┴────────┐          │
    │             │          │
[MISS]         [HIT]         │
    │             │          │
    │             ▼          │
    │      ┌──────────────┐  │
    │      │ Return from  │  │
    │      │ Cache (2xx)  │──┼──────────────┐
    │      └──────────────┘  │              │
    │             │          │              │
    │         [Skip]         │              │
    │          handler       │              │
    │                        │              │
    ▼                        │              │
 Continue to            ┌────┘              │
 Route Handler          │                   │
 (next())               ├── Request ──┐    │
    │                   │  processed  │    │
    ▼                   │  normally   │    │
 ┌──────────────────┐   │             │    │
 │Execute Business  │   │         ┌───┴────┴───┐
 │Logic             │   │         │            │
 └────┬─────────────┘   │         ▼            ▼
      │                 │    ┌────────┐   ┌──────────┐
      ▼                 │    │Check    │   │Add to    │
 ┌──────────────────┐   │    │Status   │   │Response  │
 │res.json(data)    │   │    │Code     │   │(2xx)     │
 │(intercepted!)    │   │    └───┬────┘   └──────┬───┘
 └────┬─────────────┘   │        │               │
      │                 │    ┌───┴───┐          │
      │                 │    │       │          │
      │                 │ [2xx]  [Other]       │
      │                 │    │       │          │
      │                 │    │      (Skip)     │
      │                 │    │       │          │
      │                 │    │       └─────┐   │
      │                 │    │             │   │
      │                 └────┼─────────────┼───┘
      │                      │             │
      ▼                      ▼             ▼
 ┌──────────────┐  ┌─────────────────┐ ┌──────────────┐
 │Cache.set(    │  │Return Original  │ │Return to     │
 │  key, data   │  │Response         │ │Client (2xx)  │
 │)             │  │(2xx)            │ └──────────────┘
 └──────┬───────┘  └────────┬────────┘
        │                   │
        │                   ▼
        │          ┌──────────────────┐
        │          │ Client receives  │
        │          │ cached response  │
        │          │ immediately      │
        │          └──────────────────┘
        │
        ▼
    ┌─────────────┐
    │ LRU Check   │
    │ Size > max? │
    └────┬────────┘
         │
     ┌───┴───┐
     │       │
   [No]    [Yes]
     │       │
     │       ▼
     │   ┌────────────────┐
     │   │Evict oldest    │
     │   │entry (FIFO)    │
     │   └────┬───────────┘
     │        │
     └────┬───┘
          │
          ▼
    ┌────────────────┐
    │TTL Check       │
    │Expired?        │
    └────┬───────────┘
         │
     ┌───┴───┐
     │       │
    [No]   [Yes]
     │       │
     │       ▼
     │   ┌────────────────┐
     │   │Remove from     │
     │   │cache           │
     │   └────┬───────────┘
     │        │
     └────┬───┘
          │
          ▼
    Entry managed
    successfully
```

---

## 6. Module Dependency Graph

```
┌────────────────────────────────────────────────────┐
│                   @bxz/engine                      │
└────────────────────────────────────────────────────┘
         ▲         ▲         ▲         ▲
         │         │         │         │
    ┌────┴────┬────┴─┬──────┬┴─┬──────┴┐
    │          │      │      │  │       │
┌───┴───┐  ┌───┴──┐ ┌─┴──┐┌──┴─┐ ┌────┴───┐
│types  │  │cards │ │rank3││rank5│specials│
└───┬───┘  └──┬───┘ └─┬──┘└──┬──┘ └────┬───┘
    │         │       │      │        │
    │         │   ┌───┴─┬────┘        │
    │         │   │     │             │
    │         ▼   ▼     ▼             ▼
    │     ┌──────────────────┐  ┌──────────┐
    │     │   legality       │  │  royalties
    │     └────────┬─────────┘  │(no deps) │
    │              │            └──────────┘
    └──┬───────────┤
       │           │
       ▼           ▼
    ┌──────────────────────┐
    │     score            │
    │ (memoization cache)  │
    └────────┬─────────────┘
             │
    ┌────────┴──────┬──────────┐
    │               │          │
    ▼               ▼          ▼
┌──────────┐   ┌──────────┐ ┌──────────┐
│enumerate │   │    ev    │ │adaptive  │
│          │   │(statistic│ │ Beam     │
│(uses     │   │s)        │ └──────────┘
│legality) │   │(uses     │
└──────────┘   │score)    │
               └──────────┘

                    ▲
                    │
            (imported by)
                    │
    ┌───────────────┼───────────────┐
    │               │               │
    │               │               │
    ▼               ▼               ▼
┌─────────┐   ┌─────────────┐  ┌─────────┐
│  API    │   │Cache System │  │Gemini   │
│server.ts│   │cache.ts     │  │Service  │
│         │   │score-memo   │  │         │
└─────────┘   │.ts          │  └─────────┘
              └─────────────┘
              
┌─────────────────────────────────┐
│  worker.ts (Piscina thread)     │
│  Imports: enumerate, legality   │
└─────────────────────────────────┘
```

---

## 7. Request-Response Cycle Example: /analyze

```
USER
  │
  │ POST /analyze
  │ { "cards": ["AH", "KH", ...], "beam": {...} }
  │
  ▼
API SERVER
  ├─ Rate limit check
  ├─ CORS check
  │
  ├─ Check cache key: hash(cards, beam)
  │  │
  │  ├─ HIT: return cached { count, best, legal }
  │  │
  │  └─ MISS:
  │      ├─ Validate with Zod
  │      │  ├─ 13 cards required
  │      │  ├─ Format: [2-9TJQKA][CDHS]
  │      │  └─ No duplicates
  │      │
  │      ├─ Parse cards: parse13() → Card[]
  │      │
  │      ├─ Dispatch to worker pool
  │      │  │
  │      │  └─ WORKER THREAD:
  │      │      ├─ enumerateArrangements(cards, beam)
  │      │      │  ├─ Generate C(13,5) back combos
  │      │      │  ├─ Filter by backTopK
  │      │      │  ├─ For each back:
  │      │      │  │  ├─ Generate C(8,5) middle combos
  │      │      │  │  ├─ Filter by middleTopK
  │      │      │  │  ├─ Front = remaining 3
  │      │      │  │  └─ Validate isLegalArrangement()
  │      │      │  └─ Return: Arrangement[]
  │      │      │
  │      │      ├─ Select best arrangement
  │      │      │  └─ TODO: proper EV scoring
  │      │      │     (currently: lexicographic)
  │      │      │
  │      │      └─ Return AnalyzeResult
  │      │          { count, best, legal }
  │      │
  │      ├─ Cache response
  │      │  └─ LRUCache.set(input, result)
  │      │     TTL: 30 minutes
  │      │     Max: 500 entries
  │      │
  │      └─ Return to client
  │
  └─ res.json(result)
      { count: 1287, best: {...}, legal: true, cached: false }
  
USER
  │
  │ ◄──── Response (200 OK)
  │
  └─ Renders results in UI
```

---

## 8. Data Flow: Card → Score

```
Input: "AH"
  │
  ▼
parseCard()
  ├─ Split: ["A", "H"]
  ├─ Validate: A→14, H∈CDHS
  │
  └─→ Card { r: 14, s: 'H' }
       │
       └─→ (collect 13) → Card[]
             │
             ▼
          parse13()
             ├─ Check length === 13
             ├─ Check no duplicates
             │
             └─→ Card[] (validated)
                  │
                  ├─────────────────────┐
                  │                     │
            (Scoring)            (Analysis)
                  │                     │
                  ▼                     ▼
         scoreHeadsUp(          enumerateArrangements(
            mine, opp)               cards)
              │                         │
              ├─→ Check memo cache      ├─→ C(13,5) × C(8,5)
              │                         │
              ├─→ Validate legality     ├─→ Filter by beam
              │   (if foul: skip)       │
              │                         ├─→ Validate legal
              ├─→ Rank hands            │
              │   rank5() × 3           └─→ Arrangement[]
              │   rank3() × 1               │
              │                            ├─→ Result: count
              ├─→ Compare rows             │
              │   cmp5() × 2               ├─→ Result: best
              │   cmp3() × 1               │
              │                            └─→ Result: legal
              ├─→ Check scoop
              │
              ├─→ Calculate royalties
              │
              └─→ ScoreBreakdown
                  { foul, rows, scoop,
                    myRoyalties,
                    oppRoyalties, total }
```

---

## 9. Timing Diagram (Sequential Request)

```
T0: Request arrives
T1-2ms: Rate limit check
T2-3ms: CORS validation
T3-4ms: JSON parsing
T4-5ms: Zod validation
T5-6ms: Cache lookup (MISS)
T6-8ms: Parse 13 cards
T8-15ms: Dispatch to worker thread (queue)
T15-20ms: Worker thread picks up task
T20-50ms: enumerate() execution
T50-51ms: Select best arrangement
T51-52ms: Cache result
T52-53ms: Return response

Total: ~50ms for cache miss
       ~1-2ms for cache hit

Comparison:
└─ Score endpoint (synchronous):
   - Cache hit: 2-5ms
   - Cache miss: 5-20ms
   
└─ Explain endpoint (with LLM):
   - Cache hit: 2-5ms
   - Cache miss: 2000-5000ms (Gemini API)
   
└─ EV endpoint (1000 samples):
   - Cache hit: 2-5ms
   - Cache miss: 100-500ms
```

---

## 10. Error Handling Tree

```
                    HTTP Request
                         │
                         ▼
                 ┌────────────────┐
                 │ Rate Limit?    │
                 └────┬────────┬──┘
                      │        │
                   [No]│      [Yes]
                      │        │
                      │        ▼
                      │    429 Too Many
                      │    Requests
                      │
                      ▼
                 ┌────────────────┐
                 │ CORS Origin?   │
                 └────┬────────┬──┘
                      │        │
                   [OK]│     [Reject]
                      │        │
                      │        ▼
                      │    403 Forbidden
                      │
                      ▼
                 ┌────────────────┐
                 │ Parse JSON?    │
                 └────┬────────┬──┘
                      │        │
                   [OK]│     [Error]
                      │        │
                      │        ▼
                      │    400 Bad Request
                      │
                      ▼
                 ┌────────────────┐
                 │ Zod Validate?  │
                 └────┬────────┬──┘
                      │        │
                   [OK]│     [Error]
                      │        │
                      │        ▼
                      │    400 VALIDATION_
                      │        ERROR
                      │
                      ▼
                 ┌────────────────┐
                 │ Business Logic │
                 │ Errors?        │
                 └────┬────────┬──┘
                      │        │
                   [OK]│     [Error]
                      │        │
                      │        ├─ NO_LEGAL_ARRANGEMENTS
                      │        │  → 400 No legal arrangements
                      │        │
                      │        ├─ Unexpected Error
                      │        │  → Re-throw
                      │        │
                      │        └─ ? (shouldn't reach)
                      │            → Global error handler
                      │            → 500 INTERNAL_ERROR
                      │
                      ▼
                 ┌────────────────┐
                 │ Response Ready │
                 │ (2xx)          │
                 └────────────────┘
```

