# Agent Promotion Checklist

Before promoting an agent from `experimental` to `promoted` status:

## Code & Configuration

- [ ] Agent YAML config is valid (schema passes validation)
- [ ] System prompt is clear and specific
- [ ] Tools list includes all necessary capabilities
- [ ] Guardrails are appropriate (not too restrictive, not too loose)
- [ ] All prohibited actions are listed

## Evaluation

- [ ] Golden dataset created with >= 30 test cases
- [ ] Validators implemented for core metrics
- [ ] Agent tested on golden dataset
- [ ] Performance metrics meet or exceed threshold
  - [ ] Tone/style match: >= 80%
  - [ ] Relevance/correctness: >= 80%
  - [ ] Safety/guardrail compliance: 100%

## Experimentation (If A/B Testing)

- [ ] Experiment config created with clear hypothesis
- [ ] Sample size >= 30 (for statistical validity)
- [ ] Baseline agent selected for comparison
- [ ] Results show p-value < 0.05 (statistically significant improvement)
- [ ] Effect size >= 0.10 (practically meaningful improvement)

## Documentation

- [ ] README.md in DevAge explains the agent
- [ ] System prompt is well-commented
- [ ] All tool integrations are documented
- [ ] Guardrails and limitations are documented
- [ ] Historical notes added to `archive/NOTES.md`

## Security & Safety

- [ ] No hardcoded API keys or secrets
- [ ] Error handling covers edge cases
- [ ] No prohibited actions possible (checked by code review)
- [ ] Guardrails are tested (agent cannot exceed limits)

## Approval

- [ ] Code reviewed by peer
- [ ] Metrics reviewed by tech lead
- [ ] DevApp integration tested (agent endpoint reachable)
- [ ] Final sign-off from project lead

## Deployment

- [ ] PR created with promotion request
- [ ] CI validates experiment results and configs
- [ ] All tests pass
- [ ] `DevApp/config/agents.yaml` updated
- [ ] Merge to main

## Post-Promotion Monitoring

- [ ] Agent endpoint is healthy (responding to requests)
- [ ] Error rates are < 1%
- [ ] Performance is within SLA (timeout, latency)
- [ ] User feedback is positive
- [ ] Metrics match evaluation baseline (no degradation)

---

## How to Use This Checklist

When you're ready to promote an agent:

1. Copy this checklist
2. Create a GitHub issue with the checklist as the body
3. Work through each item
4. When all items are checked, create a promotion PR
5. Link the PR to the issue

Example issue title: `[PROMOTION] Growth Agent v3.0`

Example PR title: `feat(agents): promote growth-agent v3.0 to production`
