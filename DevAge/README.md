# DevAge: AiCan Development Artifacts

This directory contains all development-time artifacts for the AiCan platform following the **[A]iCan Dev Scientific Method (ADSM)**.

## Structure
- **agents/**: Agent definitions with bus interfaces and configurations
- **experiments/**: YAML specifications for ADSM experiments (hypothesis, metrics, guardrails)
- **prompts/**: Versioned prompt templates for reproducible AI iteration
- **eval/**: Evaluation and validation scripts
- **docs/**: Development documentation

## Quick Start
1. Create a hypothesis in an issue or bus directive
2. Define experiment spec in `experiments/` with metrics and guardrails
3. Execute and validate
4. Promote to main only if all guardrails pass

See `docs/AICAN_DEV_SCIENTIFIC_METHOD.md` for full details.
