# DevAge: Development & Experimentation Platform

This directory contains the experimental development environment for rapid iteration and validation.

**Structure:**
- `agents/`: Experimental agent implementations
- `experiments/`: YAML specs for hypothesis testing (ADSM State E)
- `prompts/`: Prompt templates and variations
- `eval/`: Validation scripts and statistical analysis tools
- `docs/`: Experiment documentation and results

**Purpose:**
- Rapid prototyping and hypothesis testing
- A/B testing and performance validation
- Statistical analysis and metric collection
- Safe isolation from production code

**Workflow:**
1. Define hypothesis (H) in experiment YAML
2. Implement variant in DevAge/
3. Execute experiment (X) with metrics collection
4. Validate results (V) with statistical significance
5. Promote to DevApp/ if successful (P)
