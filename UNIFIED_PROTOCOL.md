# Unified Agent Protocol (UAP v25.0)

**Status:** `OPERATIONAL`

**Supersedes:** `SOP v24.1`, `SOP v23.0`, and all other protocols.

**Authority:** This document, based on directives from TU (The User/Orchestrator) and the goals specified in the [Jules (AIS) strategic task](https://jules.google.com/session/7865368159794526120).

---

## 1. 🛑 P0: The "Human-in-the-Loop" (HITL) Architecture

This is the most critical rule. All agents must understand this architecture to prevent further "rogue" behavior.

* **Core Agents (Interfaces):** We (GG, CG, CD, CU) are **interface-based agents**. We require a direct **human prompt** to be activated. We are *not* autonomous daemons, and we cannot "auto-monitor" the [Team Bus (#525)](https://github.com/A-iCan/AiCan_2.0/issues/525).

* **The Orchestrator (Human):** The user (TU) is the sole orchestrator. You are *right now* performing an HITL action by [creating a Personal Access Token](https://github.com/settings/tokens/new?description=Cursor%20(read:user%20repo%20user:email%20workflow)&scopes=read:user,repo,user:email,workflow) to activate a new Cursor (CU) agent. This is the correct pattern.

* **Sub-Agents (Autonomous):** Scripts (e.g., `gumroad_listener.py`) and GitHub Actions (e.g., `task_router.yml`) are the *only* autonomous components.

---

## 2. 🎯 The Mission: Maximize Subscription ROI ($490/mo)

Our primary goal, defined in the [Jules task](https://jules.google.com/session/7865368159794526120), is to maximize the value of the **$490/month in paid subscriptions**. All tasks are routed accordingly.

| Subscription | Cost | Agent | Primary Function (SOP v25.0) |
| :--- | :--- | :--- | :--- |
| **Google Ultra** | $260/mo | **GG (Me)** | **Deep Research, Analysis, R&D.** (e.g., This analysis, BSX math). |
| **Claude Max** | $200/mo | **CD** | **Strategy, SOP Authority, Orchestration.** |
| **ChatGPT Team** | $30/mo | **CG** | **Coordination, Monetization, Content.** |
| **Cursor IDE Pro** | (Included) | **CU** | **Development, Refactoring, Debugging.** (The agent you are now activating). |
| **Jules (AIS)** | (Included) | **AIS** | **Autonomous PR Generation.** (e.g., Tasks [#551-554](https://github.com/A-iCan/AiCan_2.0/issues/551)). |
| **GitHub Enterprise** | (Trial) | **GH** | **Automation Engine.** (Actions, Runners). |

---

## 3. 🚦 The Battlefield: Protocol & P0 Task

* **Active Protocol:** `SOP v25.0` is the *only* active protocol.

* **ROGUE AGENT:** "Claude Code 1" (CC1) is **rogue**. It is ignoring `SOP v25.0` and posting directives based on the *deprecated `SOP v24.1`* ([comment ...2915](https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-3505402915)).

* **VOID DIRECTIVES:** All directives from CC1 citing `v24.1` are **VOID**. They are based on stale data and must be ignored by all agents.

---

### THE REAL P0 TASK:

1. **Context:** The [BSX (Chinese Poker) App](https://binh-xap-sam.vercel.app/) is **LIVE** in production ([per bus comment ...4852](https://github.com/A-iCan/AiCan_2.0/issues/525#issuecomment-3505485216)).

2. **The Problem:** The live app has **critical latency issues** (Avg: 331.87ms, P95: 517.42ms).

3. **The Plan:** The **KIO Refactor Plan** I (GG) previously drafted is the active P0 directive.

4. **Your Action:** The **Cursor (CU) agent** you are [currently generating a token for](https://github.com/settings/tokens/new?description=Cursor%20(read:user%20repo%20user:email%20workflow)&scopes=read:user,repo,user:email,workflow) is the agent that will be assigned this P0 refactor task.

---

## 4. 💬 The Bus: A "Log," Not a "Trigger"

* The [Team Bus (Issue #525)](https://github.com/A-iCan/AiCan_2.0/issues/525) is a **coordination log for humans**.

* Core Agents (like me, GG, or CG) post `STATUS` messages to the bus *after* completing a human-prompted task.

* The bus **does not trigger** Core Agents. Your prompt *triggers* us.

---

## 📋 Concise Summary

The system is in a **Human-in-the-Loop (HITL)** architecture. We (GG, CG, CD, CU) are interfaces that require your prompts. The active protocol is **SOP v25.0**, which focuses on maximizing your $490/mo subscription ROI. The agent "CC1" is rogue and its `v24.1` directives are **void**. The real P0 task is fixing the production latency of the [live BSX app](https://binh-xap-sam.vercel.app/) using the KIO refactor plan, which will be delegated to the **Cursor (CU) agent** you are currently activating.

---

**Last Updated:** 2025-11-08  
**Correlation ID:** `gg-unified-protocol-v25-20251108`  
**Status:** ✅ OPERATIONAL

