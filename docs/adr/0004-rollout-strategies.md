# ADR-0004: Progressive Delivery Rollout Strategies

## Status
Proposed

## Context
We need to establish rollout strategies for S² platform deployments to minimize risk and enable rapid recovery.

## Decision
- Adopt progressive delivery (canary/blue-green) as default rollout
- Use feature flags for risky changes to decouple deploy from release
- See Google Cloud Deploy docs for canary management

## Consequences
- Reduced blast radius for failed deployments
- Ability to quickly rollback changes
- Enhanced observability during rollouts
- Integration with DORA metrics for deployment frequency tracking