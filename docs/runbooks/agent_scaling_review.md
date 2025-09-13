# Agent Scaling Review (Fast Path)
**Proceed to spawn up to 8 subteams** only if ALL true:
- Team size ≤ policy.team_size_max AND comms channels ≤ policy.comms_channel_cap (n(n-1)/2)
- Consecutive green releases ≥ cooldown_releases AND DORA targets met
- Security gates = pass (CodeQL/Trivy/SBOM/OIDC); Hallucination score ≤ threshold
- Span-of-control after branching ≤ direct_reports_max for every lead

**Otherwise**: Stabilize (improve outcomes, reduce risk, split pods to cut comms paths).

## Current System Status
- Real agents: ~80 processes
- Dashboard claims: 38 agents  
- Accuracy: ~47% (needs improvement)
- Spider-Sense: 325+ hallucinations detected
- Recommendation: STABILIZE before scaling

## Quick Commands
```bash
# Check current system scaling decision
bin/agent_scale .s2_metrics/current_system_metrics.json --print

# Run comprehensive smoke test  
scripts/test/mandatory_smoke.sh

# View scaling decisions history
cat .s2_logs/analysis/scale_decisions.jsonl
```
