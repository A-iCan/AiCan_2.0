# Agent Platform Wave (CU3)

This directory houses the initial Agent Platform artifacts requested in CC1's Wave 4 directive. The goal is to make every AiCan agent shippable through an internal marketplace with consistent manifests, semantic versioning, and automated validation.

## Deliverables in this iteration

1. **Manifest Template** – A canonical YAML scaffold that every agent must fill out before onboarding to the marketplace.
2. **Sample Manifest** – A reference manifest (`git_pr_creator.yaml`) showing how to document an existing agent (`DevAge/aican/agents/git_pr_creator.py`).
3. **Validation Harness** – `scripts/agent_platform_validate.py` plus a pytest wrapper that enforces schema, semantic versioning, and file existence checks.

These assets unblock Wave 4 tasks #21-30 by giving CC/ CU sessions a repeatable way to register, version, and test new agents.

## Manifest schema (v1)

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `id` | string | ✅ | Snake_case identifier used in registry keys |
| `name` | string | ✅ | Human-friendly agent name |
| `version` | string (semver) | ✅ | Must follow `MAJOR.MINOR.PATCH` |
| `owner` | string | ✅ | Owning team or agent |
| `description` | string | ✅ | 1-2 sentence summary |
| `entrypoint.path` | string | ✅ | Relative path to Python file |
| `entrypoint.class` | string | ✅ | Primary class in the file |
| `capabilities` | list[string] | ✅ | High-level skills |
| `interfaces.inputs` | list[string] | ⬜️ | Expected inputs |
| `interfaces.outputs` | list[string] | ⬜️ | Outputs or artifacts |
| `tests` | list[object] | ✅ | Each entry must include `name` + `command` |
| `tags` | list[string] | ⬜️ | Search keywords |
| `runbook` | string | ⬜️ | Link to operational docs |

## Versioning standard

- Start at `1.0.0` for agents that have passed validation.
- Increment **PATCH** for bug fixes that do not change the interface.
- Increment **MINOR** for backward-compatible capability additions.
- Increment **MAJOR** when inputs/outputs change or backward compatibility breaks.

## Validation workflow

1. Author or update a manifest in `DevAge/agent_platform/manifests/`.
2. Run `python3 scripts/agent_platform_validate.py` locally.
3. Commit manifest + any agent changes in the same PR.
4. CI runs `tests/test_agent_platform_validation.py`, which calls the validator in subprocess mode.

Manifest validation fails if:

- Required fields are missing
- Version strings are not semver compliant
- Entrypoint file does not exist
- Capabilities/tests are empty or improperly typed

## Next steps (future waves)

- Auto-generate HTML marketplace listings from manifests
- Wire manifests into deployment orchestrator
- Extend validation harness to execute declared test commands in sandboxes
- Publish agent catalog API for DevApp UX

CU3 will iterate on these assets as CC1 posts additional directives.
