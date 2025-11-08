# BSX Real-Money Play Integration Analysis
## Risk-Graded Assessment: Where Users Can Play Classic Chinese Poker for Real Money

**Analysis Date:** 2025-11-07T11:50:00Z  
**Correlation ID:** `cursor-two-real-money-analysis-2025-11-07T11:50:00Z`  
**Authority:** Standard Operating Procedure v24.1  
**Framework:** No, No, Prove It (NNP) + Risk-First Assessment

---

## Executive Summary

**Best Rules Match (Highest Risk):** IDNPoker / ShenPoker via agents
- Exact thirteen-card, three-five-five arrangement match
- World Poker Deals explicitly flags as "high risk" and "Guarantee from us: no"
- Requires strict bankroll hygiene and session-only balances

**Club Applications (Semi-Fit):** PPPoker / PokerBROS / X-Poker
- Classic closed Chinese Poker exists in some clubs but inconsistent
- Unregulated agent ecosystems with reputation-based money layer
- Not recommended as primary GTM path

**OFC-Only Sites (Not BSX Rules):** TonyBet and similar
- Open-Face Chinese is a different game (face-up, draw rounds)
- Not a match for BSX closed three-five-five solver experience

---

## Platform Assessment

### Tier One: IDNPoker / ShenPoker (Agent-Based)

**Rules Alignment:** Direct Match
- IDNPoker advertises thirteen-card game arranged into three lines (front/middle/back)
- This is classic Chinese Poker / Capsa Susun, matching BSX rules exactly

**Account and Fund Mechanics:**
- Typically accessed through agent services like World Poker Deals
- No Know Your Customer required
- Cryptocurrency deposits and withdrawals via agent
- World Poker Deals review (2025) highlights:
  - "High level of risk"
  - "Guarantee from us: no"
  - Recommends keeping only session money
  - Recommends frequent withdrawals
  - Third-party tools (Heads-Up Displays, bots) banned
  - Confiscation risk if caught using tools

**Bottom Line for BSX:**
- Most accurate rules match with active traffic in Asian time zones
- Users carry platform and agent risk
- Requires strict bankroll hygiene and "test withdrawals first" playbooks

---

### Tier Two: PPPoker / PokerBROS / X-Poker (Club Applications)

**Rules Alignment:** Mixed Availability
- Platform catalogs consistently list Open-Face Chinese ("Chinese Poker" in their wording)
- Classic closed Chinese Poker (Capsa/Pusoy) exists in some clubs/unions (especially Asia-facing)
- Availability not guaranteed and changes with club ecology

**Money Flow and Compliance:**
- Club/agent ecosystems
- Applications themselves state chips have no real-money value
- Agents handle buy-ins and cash-outs off-platform
- Entire money layer is unregulated and reputation-based

**Bottom Line for BSX:**
- Possible secondary pool to scout for Capsa tables
- Do not build Go-To-Market strategy on it
- Use only if stable union offering Capsa Susun plus reliable agents can be verified

---

### Tier Three: OFC-Only Sites

**TonyBet and Similar:**
- Popularized Open-Face Chinese events
- Different game: face-up, draw rounds
- Not a match for BSX closed three-five-five solver experience

---

## Legal and Regulatory Reality Check

**United States Context:**
- Online poker is only legal where states license it
- Oregon does not currently offer regulated online poker
- Major licensed operators are not available in Oregon
- Unregulated agent applications operate in gray/black market with Terms of Service, geographic, and Virtual Private Network pitfalls

**Implication:** This should factor into risk model and Go-To-Market strategy.

---

## Keep / Integrate / Omit Verdict

### KEEP (Primary Path with Guardrails)

**IDNPoker/ShenPoker Path:**
- Primary rules-accurate liquidity source
- Hard guardrails required:
  - Session-only balances
  - Micro-test withdrawal before volume
  - No third-party tools
  - Documented agent Service Level Agreements

### INTEGRATE (Secondary Features)

**1. PPPoker Scouting:**
- Create agent-neutral "Capsa Finder" script/process
- Audit partner clubs weekly for active Pusoy/Capsa tables
- Log blinds, occupancy, union name, observed rule conformity
- Use findings to turn "Play Online" button on/off by region/time-of-day

**2. Compliance Banner and Lockouts:**
- Warn on geographies without licensed operators
- Highlight third-party-tool bans and confiscation risk
- Quote World Poker Deals and ShenPoker terms

### OMIT (For Now)

**OFC-Only Integrations:**
- Nice future add-on but not core BSX promise
- Do not integrate until BSX adds Open-Face Chinese mode

---

## IDNPoker/ShenPoker Risk Playbook

### 1. Agent Diligence

- Use only documented agents with verifiable track record
- Note World Poker Deals review calls room "high level of risk" and gives no guarantee
- Start with $100-$200 trial
- Withdraw immediately to verify cashout path

### 2. Operational Hygiene

- Keep session-only bankroll on site
- Never use Heads-Up Displays or bots
- Expect cryptocurrency rails
- Keep screenshots and receipts
- Maintain ledger

### 3. Time-Zone Strategy

- Highest liquidity is Asia primetime
- World Poker Deals lists peak windows and traffic for ShenPoker
- Plan coaching, streams, and content drops around those hours

---

## Why This Aligns with BSX

**Game Model Parity:**
- IDNPoker page describes exact thirteen-card, three-line structure BSX optimizes for
- Solver/advice user experience maps one-to-one to live pool

**No Heads-Up Display Assumptions:**
- World Poker Deals anti-tool stance matches BSX "fair play" positioning
- BSX provides manual entry plus strategy rather than in-client automation
- Keeps BSX away from tool-ban trouble

---

## Contingency Plan

**If Risk Is Unacceptable:**

**United States-Legal Path:**
- No regulated online Chinese Poker market in Oregon
- Pivot near-term monetization to:
  - BSX training and coaching
  - Content creation
  - Live-club partnerships
- Wait until licensed operator exists
- Reference content can cover Open-Face Chinese (TonyBet et al.) as adjacent variant but not core

---

## Implementation Priority

**Priority Zero (Immediate):**
- Compliance banner with risk warnings
- Geographic lockouts for regions without licensed operators
- Agent diligence documentation

**Priority One (Fast Follow):**
- Capsa Finder script specification
- Weekly club scouting process
- Play Online button toggle logic

**Priority Two (Future):**
- Open-Face Chinese mode (if demand exists)

---

**Framework Compliance:** No, No, Prove It (NNP) + Risk-First Assessment  
**Standard Operating Procedure:** v24.1  
**Evidence:** Platform reviews, Terms of Service analysis, industry reporting

