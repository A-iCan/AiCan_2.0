# BSX Phase 2 – Manual Entry → Best-Play Advisor (REST + LangGraph + Quotas)

## Scope

- Add `/api/v1/arrange`, `/api/v1/simulate`, `/api/v1/opponent` endpoints
- Heuristic candidate generator + information-set Monte Carlo scaffold
- Hard foul detection and royalties placeholder
- Integration tests; fail-closed error handler
- Hooks for Quota Manager and Subscription-First Router
- OpenAPI 3.1 spec

## Risk/Guardrails

- p95 ≤ 150 ms at rolloutBudget=0 (heuristic only), ≤ 600 ms at rolloutBudget ≤ 2k
- Graceful degrade to heuristic-only when quotas saturate
- No secrets in code; fail-closed on evaluator exceptions

## Verification

- `pnpm -F bsx-api test:integration` (or npm/yarn equivalent)
- Try: POST `/api/v1/arrange` with 13 cards; POST `/api/v1/simulate` with chosen split

## Keep / Integrate / Omit

**Keep:**
- Quota Management and Subscription-First routing (Google Gemini Ultra + Jules first; metered APIs only as budgeted fallbacks)
- Two-tier agent architecture (autonomous backend runs the "80% grind"; human sign-off only)

**Integrate:**
- Phase 2 REST layer for manual 13-card entry → arranger → evaluator with information-set Monte Carlo
- LangGraph as the stateful conductor around the REST tasks (plan → execute → analyze) with Quota Manager hooks
- Automated field metrics (production telemetry + Non-Negative Production scorecards)

**Omit:**
- Blocking on pre-deployment baselines: move rigor into Phase 0 field testing with automated measurement
- Cost-heavy orchestration (Opus/"emergency model") except under Fail Fast Succeed Sooner gates
- Manual orchestration ("Interface Problem")

## Adversarial Soundness

- **Immediate field testing** satisfies Artificial Intelligence-Driven Scientific Method by treating deployment as a controlled experiment with enforced telemetry and Non-Negative Production guardrails
- **Subscription-First routing** ensures Google Ultra + Jules handle orchestration and coding; metered models are constrained by daily budgets
- **Fail Fast Succeed Sooner**: evaluator scales via rollout budgets; under load or quota pressure, it degrades deterministically to heuristic-only with explicit banners and telemetry
- **Human Orchestrated Model** compliance is preserved by gating merges on integration tests and zero-regression, while humans review only the 10% high-leverage changes

