# DevAge: Agents & Experiments Layer

**Purpose**: Define, experiment on, and evaluate AI agents before they reach production (DevApp).

## Key Rules

1. **No agent reaches production without evaluation**
2. **Experiments must have N >= 30 samples**
3. **Promotion requires p-value < 0.05** (where applicable)
4. **Document all decisions** in `archive/NOTES.md`

## Structure

- `agents/` – Agent definitions (YAML configs with prompts, tools, guardrails)
- `prompts/` – Reusable system prompts
- `experiments/` – Experiment configs and results
- `eval/` – Golden datasets, validators, evaluation runners
- `archive/` – Historical research and deprecated configs

## Workflow: From Idea to Production

```
1. Create agent variant in agents/experimental/[name].yaml
2. Write golden dataset in eval/golden_datasets/
3. Run ./eval/validators/ on the agent
4. If passes: move to agents/[name].yaml with status: "promoted"
5. Update DevApp/config/agents.yaml to reference it
6. Monitor metrics in production
```

## Example: New Growth Agent Variant

```bash
# 1. Create experimental config
cp agents/growth-agent.yaml agents/experimental/growth-v3-multithread.yaml
# Edit: change system_prompt, version: "v3.0"

# 2. Create golden dataset
vim eval/golden_datasets/growth-emails-v3.json

# 3. Validate
./eval/validators/tone-validator.py \
  --agent=agents/experimental/growth-v3-multithread.yaml \
  --dataset=eval/golden_datasets/growth-emails-v3.json

# 4. Run A/B test
vim experiments/growth-v2-vs-v3/config.yaml
./scripts/run_evaluation.sh --experiment=growth-v2-vs-v3

# 5. If results look good, promote
mv agents/experimental/growth-v3-multithread.yaml agents/growth-agent-v3.yaml
# Update status to "promoted" in the file

# 6. Update DevApp
vim DevApp/config/agents.yaml
# Add: growth-agent v3.0 as promoted
```

**See**: `docs/PLATFORM_MODEL.md` for full architecture.
