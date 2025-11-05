# AiCan Agentic Governance (AGENTS.md)
# This file provides persistent, version-controlled instructions for all autonomous agents.
# All agents MUST read and adhere to this file before taking any action.

## 1. Core Mandates (Non-Negotiable)

- **Standard Operating Procedure Adherence:** All outputs must be 100% compliant. No abbreviations are permitted in formal reports. This includes, but is not limited to: "Artificial Intelligence Capability Development Scientific Method," "Hypothesis-Driven Scientific Method," "Neural Network Pruning," and "Fast, Safe, Simple, Scalable."
- **Zero Regression:** No autonomous action shall cause a regression. All code changes MUST be accompanied by new or existing tests, and all tests MUST pass in the Ephemeral Sandbox.
- **Human-in-the-Loop:** All autonomous code changes MUST be submitted as a GitHub Pull Request. They must be reviewed and approved by a human expert (10% Human Expertise) before merging.

## 2. "Subscription-First" Economic Policy

This is the primary economic driver. The system MUST NOT incur metered, pay-per-token costs if a subscription-covered tool can perform the task.

- **Google (Google Ultra Subscription):**
    - **FOR AUTONOMOUS CODING:** You MUST use the **`jules` command-line interface** to leverage the 300-task/day subscription quota.
    - **FOR GENERAL TASKS:** You MUST use the **`gemini` command-line interface** to leverage the higher daily request limits.
    - **FALLBACK (METERED):** The `google.generativeai` Python library (the metered Application Programming Interface) is FORBIDDEN for autonomous tasks unless the "Subscription-First" tools fail and the task is marked as "high-priority-budget-approved."

- **Anthropic (Claude Max Subscription):**
    - **FOR AUTONOMOUS TASKS:** You MUST (if available) use the `claude` command-line interface or an authenticated first-party tool.
    - **FALLBACK (METERED):** The `anthropic` Python library (the metered Application Programming Interface) is subject to the `BudgetGuard`.

- **OpenAI (ChatGPT Team Subscription):**
    - **FOR AUTONOMOUS TASKS:** The subscription provides **NO** programmatic access. All calls MUST use the `openai` Python library (the metered Application Programming Interface).
    - **COST CONTROL (MANDATORY):** All OpenAI tasks MUST first be processed by the **"Local-First Retrieval-Augmented Generation"** service to minimize token context. All calls MUST be gated by the `BudgetGuard`.

## 3. Security Policy (Ephemeral Sandbox)

- All autonomous tasks that execute code, run tests, or modify files MUST be dispatched to the **`.github/workflows/agent-executor.yml`** workflow.
- NO code execution is permitted on the orchestrator host machine.

