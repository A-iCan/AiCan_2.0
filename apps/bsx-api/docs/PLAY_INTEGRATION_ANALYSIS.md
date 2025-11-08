# BSX Real-World Play Integration Analysis
## Adversarial Assessment: Where Users Can Play Classic Chinese Poker

**Analysis Date:** 2025-11-07T11:20:00Z  
**Correlation ID:** `cursor-two-play-integration-analysis-2025-11-07T11:20:00Z`  
**Authority:** Standard Operating Procedure v24.1  
**Framework:** No, No, Prove It (NNP) + Fast, Safe, Simple, Scalable (F2S2)

---

## Alignment Definition

**BSX implements classic Chinese Poker:**
- Thirteen cards arranged three-five-five (Front three, Middle five, Back five)
- Foul condition: Back less than Middle or Middle less than Front
- Regional names: Mậu Binh, Binh Xập Xám, Capsa Susun, Pusoy
- **Requirement:** Partner platforms must match these exact mechanics (not Open-Face Chinese variants)

---

## Platform Assessment (Ranked by Alignment + Risk)

### Tier One: Social/Free Applications (Exact Rules, Lowest Risk)

**1. ZingPlay "Pusoy / Chinese Poker / 十三水" (iOS)**
- **Alignment:** Explicitly states thirteen cards into two five-card hands plus one three-card hand
- **Risk Level:** Zero (social/free, no banking, no Virtual Private Network required)
- **Use Case:** User acquisition and practice without money
- **Link:** Available on Apple App Store

**2. "Four of a Kind – Capsa Susun | Pusoy" (Android)**
- **Alignment:** Describes classic three-five-five arrangement and foul condition
- **Risk Level:** Zero (social/free application)
- **Use Case:** Android counterpart for practice
- **Link:** Available on APKFab

**3. Red Koda / KK "Mậu Binh – KK" (Android)**
- **Alignment:** Vietnamese rules page covers thirteen-card three-five-five and binh lủng (foul) semantics
- **Risk Level:** Zero (social/free application)
- **Use Case:** Rules reference and practice
- **Link:** Available on APKPure

**Why These Help:**
- Exact mechanics match BSX implementation
- Zero banking or Virtual Private Network exposure
- Users can practice while BSX monetization funnels run (coaching, scenarios, Expected Value charts)

---

### Tier Two: Club/Agent Ecosystems (Exact Game, High Risk)

**1. ShenPoker (IDNPoker Network)**
- **Alignment:** Exact classic Capsa Susun game
- **Risk Level:** High (agent deposits/withdrawals, no United States regulation)
- **Operational Constraints:**
  - No Heads-Up Displays or bots allowed
  - One table per account
  - Unusual chip currency
  - Agent-mediated deposits (no direct cashier)
  - World Poker Deals review warns about ecosystem quirks
  - Recommendation: Do not keep more money than needed for a session

**2. X-Poker / PPPoker (Club Setups)**
- **Alignment:** Chinese Poker/Mậu Binh offered (availability varies by club)
- **Risk Level:** High (agent-mediated, not United States regulated)
- **Operational Constraints:** Club-dependent availability

**Risk Assessment:**
- These networks require third-party agents
- Sometimes require Virtual Private Networks
- Operate outside United States regulation
- Even promoters flag risks
- Third-party tools banned (funds can be confiscated)
- **Verdict:** Not low-risk for BSX recommendation

---

### Tier Three: Near-Match Variant (Open-Face Chinese)

**TonyBet Poker (Open-Face Chinese)**
- **Alignment:** Open-Face Chinese variant (not classic thirteen-card set-once logic)
- **Risk Level:** Low (legitimate platform)
- **Use Case:** Only acceptable if BSX adds Open-Face Chinese mode later
- **Link:** Available on Apple App Store

---

## Oregon Legal Reality

**Current Status (May 2025):**
- Oregon has no state-licensed real-money online poker
- Industry summaries list Oregon as "online poker forbidden/not authorized"
- United States-regulated poker applications are not an option for Chinese Poker in Oregon

**Implication for BSX:**
- For Portland-based user base, social/sweepstakes funnels are safest scalable monetization path
- Training and Expected Value tools are compliant
- Sending users to agent networks introduces legal and custody risk we cannot control

---

## Keep / Integrate / Omit Verdict

### KEEP (Immediate Implementation)

1. **Link BSX "Play Live Now" buttons to social applications**
   - ZingPlay (iOS) and Android Capsa pages
   - Geo-agnostic, exact rules match
   - Use Uniform Resource Locator tracking parameters to capture outbound conversion

2. **Add "Practice on Social" Call-to-Action**
   - Import hand from manual entry flow
   - Users can replicate hands they just played

### INTEGRATE (Fast Follow)

1. **Scenario-of-the-Day Feature**
   - Match variants documented on Android pages (Six Pairs, Three Straights, etc.)
   - Gated for subscribers

2. **Royalties Explainer**
   - Match variants from social applications
   - Educational content for users

3. **Optional Open-Face Chinese Mode**
   - Behind beta flag
   - Only if expanding to that audience later

### OMIT (For Now)

1. **Direct Steering to Agent/Club Money Games**
   - IDNPoker, PPPoker, X-Poker
   - Risk factors: agent custody, potential Terms of Service violations, Know Your Customer ambiguity, lack of United States regulation
   - Even advocates advise session-only balances
   - If personally chosen, do not commingle with BSX branding

---

## Implementation Priority

**Priority Zero (Immediate):**
- Social application links in BSX user interface
- "Practice on Social" Call-to-Action
- Hand import functionality

**Priority One (Fast Follow):**
- Scenario-of-the-Day templates
- Royalties explainer content
- Outbound conversion tracking

**Priority Two (Future):**
- Open-Face Chinese mode (if demand exists)

---

## Risk Mitigation

**For Social Applications:**
- ✅ Zero legal risk (free applications)
- ✅ Zero operational risk (no banking, no Virtual Private Network)
- ✅ Exact rules alignment

**For Agent Ecosystems:**
- ❌ High legal risk (not United States regulated)
- ❌ High operational risk (agent custody, Terms of Service violations)
- ❌ Cannot control user funds or platform policies

**Recommendation:** Focus on social applications for user acquisition and practice, monetize through BSX coaching and tools.

---

**Framework Compliance:** No, No, Prove It (NNP) + Fast, Safe, Simple, Scalable (F2S2)  
**Standard Operating Procedure:** v24.1  
**Evidence:** Platform reviews, legal summaries, Terms of Service analysis

