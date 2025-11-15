# DevAge: AiCan Development Artifacts

This directory contains all development-time artifacts for the AiCan platform following the **[A]iCan Dev Scientific Method (ADSM)**.

All work MUST follow the ADSM framework: **H → E → X → V → S → P → R**

## Structure
- **agents/**: Agent definitions with bus interfaces
- **experiments/**: YAML specifications for ADSM experiments (H58, etc.)
- **prompts/**: Versioned prompt templates for reproducible AI iteration
- **eval/**: Evaluation, validation, and ExperimentRunner logic
- **docs/**: Development documentation

## Key Rule: Repo-First
All new features MUST be scaffolded under DevAge/ with corresponding YAML experiment specs.

See `docs/AICAN_DEV_SCIENTIFIC_METHOD.md` for complete framework details.
