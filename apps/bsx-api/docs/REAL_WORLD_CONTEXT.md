# BSX Real-World Context: Worldpokerdeals (WPD) Integration

**Documentation Date:** 2025-11-07  
**Authority:** Standard Operating Procedure v24.1  
**Purpose:** Context for BSX Application Programming Interface real-world deployment

---

## Worldpokerdeals Account Setup Process

### Step-by-Step Guide

1. **Contact WPD Manager**
   - Contact methods: Live Chat, Telegram, Discord, WhatsApp, Email
   - Specify IDNPoker network access request
   - Request ShenPoker account (flagship skin for IDNPoker)

2. **Account Creation**
   - Agent handles account creation
   - Generally no identity verification (Know Your Customer) required
   - Account details provided by agent

3. **Deposit Process**
   - Deposit sent to WPD agent (not directly to poker site)
   - International players use cryptocurrencies (Bitcoin, USDT/Tether)
   - Minimum deposit: $100 USD
   - Agent credits ShenPoker account with chip balance

4. **Platform Access**
   - Virtual Private Network required (set to approved Asian country)
   - Download ShenPoker client software (link provided by agent)
   - Log in with agent-provided credentials
   - Find game: "Capsa Susun" (regional name for Binh Xap Xam)

5. **Withdrawal Process**
   - Contact WPD agent to request withdrawal
   - Agent removes chip balance from playing account
   - Agent sends corresponding cryptocurrency value

---

## Critical Risks and Warnings

### Official WPD Statements

1. **No Guarantee Policy**
   - WPD offers "money guarantee" for some services (e.g., Peer-to-Peer applications)
   - **ShenPoker explicitly excluded:** "Guarantee from us: no"

2. **High Risk Classification**
   - Platform officially described as "poker room with a high level of risk"
   - Recommendation: Keep minimal funds in account
   - Withdraw regularly after sessions

3. **Third-Party Software Ban**
   - All tracking software (Heads-Up Displays) banned
   - Bots and seating scripts strictly prohibited
   - Violation results in fund confiscation

---

## BSX Application Programming Interface Integration Context

### Use Case Alignment

**Our BSX Application Programming Interface provides:**
- Manual card entry → best-play advice
- Foul-proof candidate generation
- Expected Value Monte Carlo simulation
- Opponent profile management

**Real-world application:**
- Players use BSX Application Programming Interface to get advice on hand arrangements
- Advice helps avoid fouls (critical for not losing chips)
- Expected Value calculations help optimize play decisions
- Opponent profiles help model different player styles

### Risk Considerations for API Users

1. **No Third-Party Software Policy**
   - BSX Application Programming Interface must be used manually (not automated)
   - Cannot integrate directly with ShenPoker client (would violate terms)
   - Players manually enter cards from their screen

2. **High Risk Environment**
   - API advice must be accurate (fouls result in chip loss)
   - Non-Negative Production guardrail critical
   - Field telemetry essential for validation

3. **Minimal Funds Strategy**
   - API helps optimize each session
   - Expected Value calculations support bankroll management
   - Regular withdrawal recommendations align with WPD guidance

---

## Implementation Notes

### API Design Decisions Validated

1. **Foul-Proof Enumeration**
   - Critical for high-risk environment
   - Prevents costly mistakes
   - Aligns with "minimal funds" strategy

2. **Manual Entry Interface**
   - Required by platform restrictions
   - No automated card reading possible
   - Simple, fast input essential

3. **Expected Value Calculations**
   - Helps optimize bankroll decisions
   - Supports "withdraw regularly" strategy
   - Monte Carlo simulation provides confidence intervals

4. **Field Telemetry**
   - Essential for validating advice accuracy
   - Tracks foul rates (must stay near zero)
   - Supports Hypothesis Zero Method validation

---

## Compliance Considerations

### Terms of Service Alignment

- ✅ **Manual Use Only:** API designed for manual card entry
- ✅ **No Automation:** No bot integration or automated play
- ✅ **Advisory Only:** API provides advice, not automated actions
- ✅ **Player Responsibility:** Players make final decisions

### Risk Mitigation

- ✅ **Foul Prevention:** Enumeration engine filters all fouls
- ✅ **Accuracy Validation:** Field telemetry tracks success rates
- ✅ **Non-Negative Production:** Guardrails prevent regression
- ✅ **Transparency:** Coordination Pattern Protocol provides audit trail

---

**Note:** This documentation provides context for understanding real-world BSX Application Programming Interface deployment. The API itself does not interact with WPD or ShenPoker platforms directly, maintaining compliance with platform restrictions.

