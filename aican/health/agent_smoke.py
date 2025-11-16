"""Agent Smoke Harness

Non-destructive checks to answer one question:

    "Can the core agents import and minimally instantiate right now?"

This is designed to be:
- Safe: no live API calls (Gmail, Notion, n8n, etc.)
- Honest: we capture import errors and init requirements instead of hiding them
- Composable: usable from CLI, CI, and verify_claim.py
"""

from __future__ import annotations

import importlib
import inspect
import json
from dataclasses import dataclass, asdict
from typing import Dict, Optional


# Canonical modules for monetization + orchestration spine.
# Extend this map as new agents become production-grade.
CANONICAL_AGENT_MODULES: Dict[str, str] = {
    "gmail_product_agent": "aican.agents.gmail_product_agent",
    "email_agent": "aican.agents.email_agent",
    "notion_integration_agent": "aican.agents.notion_integration_agent",
    "n8n_automation_agent": "aican.agents.n8n_automation_agent",
    "product_agent_h59": "aican.agents.product_agent_h59",
    # Uncomment when ready / verified:
    # "gumroad_sale_listener": "aican.agents.gumroad_sale_listener",
}


@dataclass
class AgentSmokeResult:
    """Result of a single agent smoke check."""

    name: str
    module: str
    import_ok: bool
    class_found: bool
    instantiation_ok: bool
    error: Optional[str] = None


def _smoke_one(name: str, module_path: str) -> AgentSmokeResult:
    """Attempt to import the module and (safely) instantiate the first *Agent class.

    Rules:
    - Import errors are captured, not raised.
    - If no class ending in 'Agent' exists, we mark class_found=False.
    - If __init__ requires non-default args, we do NOT guess; we treat this as partial
      success (import_ok=True, class_found=True, instantiation_ok=False) with an
      explanatory error.
    """
    # 1) Import module
    try:
        module = importlib.import_module(module_path)
    except Exception as exc:  # noqa: BLE001
        return AgentSmokeResult(
            name=name,
            module=module_path,
            import_ok=False,
            class_found=False,
            instantiation_ok=False,
            error=f"ImportError: {exc!r}",
        )

    # 2) Find an Agent class
    agent_cls = None
    for attr_name in dir(module):
        attr = getattr(module, attr_name)
        if inspect.isclass(attr) and attr_name.lower().endswith("agent"):
            agent_cls = attr
            break

    if agent_cls is None:
        return AgentSmokeResult(
            name=name,
            module=module_path,
            import_ok=True,
            class_found=False,
            instantiation_ok=False,
            error="No *Agent class found in module.",
        )

    # 3) Try to instantiate without guessing API keys or configs
    try:
        sig = inspect.signature(agent_cls)
        required_params = [
            p
            for p in sig.parameters.values()
            if p.name != "self"
            and p.default is inspect._empty
            and p.kind
            not in (
                inspect.Parameter.VAR_POSITIONAL,
                inspect.Parameter.VAR_KEYWORD,
            )
        ]

        if required_params:
            # We refuse to guess config/API keys here; this is still useful information.
            return AgentSmokeResult(
                name=name,
                module=module_path,
                import_ok=True,
                class_found=True,
                instantiation_ok=False,
                error=(
                    "Requires init args: "
                    + ", ".join(p.name for p in required_params)
                ),
            )

        # If we reach here, we can safely instantiate with defaults
        agent_cls()  # type: ignore[misc]
        return AgentSmokeResult(
            name=name,
            module=module_path,
            import_ok=True,
            class_found=True,
            instantiation_ok=True,
            error=None,
        )
    except Exception as exc:  # noqa: BLE001
        return AgentSmokeResult(
            name=name,
            module=module_path,
            import_ok=True,
            class_found=True,
            instantiation_ok=False,
            error=f"InitError: {exc!r}",
        )


def run_agent_smoke_checks(
    modules: Optional[Dict[str, str]] = None,
) -> Dict[str, AgentSmokeResult]:
    """Run smoke checks for all configured modules.

    Returns a dict keyed by logical name with AgentSmokeResult values.
    """
    modules = modules or CANONICAL_AGENT_MODULES
    results: Dict[str, AgentSmokeResult] = {}
    for name, module_path in modules.items():
        results[name] = _smoke_one(name, module_path)
    return results


def results_to_json(results: Dict[str, AgentSmokeResult]) -> str:
    """Serialize results as JSON for CLI, CI, or message bus."""
    payload = {
        "ok": all(r.import_ok for r in results.values()),
        "agents": {name: asdict(r) for name, r in results.items()},
    }
    return json.dumps(payload, indent=2, sort_keys=True)


def main() -> None:
    """CLI entrypoint (so this file is directly runnable if needed)."""
    results = run_agent_smoke_checks()
    print(results_to_json(results))


if __name__ == "__main__":
    main()
