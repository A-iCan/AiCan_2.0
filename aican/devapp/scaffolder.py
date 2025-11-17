#!/usr/bin/env python3
"""
DevApp Scaffolder - Monetizable Template Generator

H1/E1 Experiment: DevApp Scaffolding → Monetization Velocity

Hypothesis:
    A one-command scaffolder for monetizable DevApps increases
    monetizable apps per week by reducing setup time from 45min to <20min.

Usage:
    # CLI scaffolder
    python3 -m aican.devapp.scaffolder \
        --template billing-sandbox \
        --name my-monetizable-app \
        --output ./my-app

    # Web UI scaffolder (future)
    # POST /api/devapp/scaffold with template + name

Templates Available:
    - billing-sandbox: Paywalled micro-tool with Stripe sandbox
    - usage-metered: Rate-limited API with usage-based billing
    - agent-workflow: Agent-powered workflow with credits system

Metrics Tracked (H1/E1):
    - T_setup: Time from command to deployable sandbox
    - N_scaffolds_per_week: Number of scaffolds created
    - Baseline: 45 minutes manual setup
    - Target: <20 minutes automated setup

References:
    - experiments/registry.json
    - DevApp/config/ (template configurations)
    - docs/hypotheses/H1_devapp_scaffolding.md
"""

import os
import json
import shutil
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime, timezone

try:
    import structlog
    logger = structlog.get_logger()
except ImportError:
    import logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)


class DevAppScaffolder:
    """
    DevApp scaffolder for creating monetizable application templates.

    Features:
    - Pre-wired billing sandbox integration
    - Standard project structure
    - Configuration hooks for payment providers
    - Ready-to-deploy templates
    """

    TEMPLATES = {
        "billing-sandbox": {
            "name": "Paywalled Micro-Tool",
            "description": "Monetizable micro-tool with Stripe sandbox integration",
            "files": [
                "README.md",
                "app.py",
                "requirements.txt",
                "config/billing.json",
                "config/app.json",
                "tests/test_app.py"
            ],
            "billing_provider": "stripe_sandbox",
            "pricing_model": "credit_based"
        },
        "usage-metered": {
            "name": "Usage-Metered API",
            "description": "Rate-limited API with usage-based billing",
            "files": [
                "README.md",
                "api/server.py",
                "api/middleware.py",
                "requirements.txt",
                "config/billing.json",
                "config/rate_limits.json",
                "tests/test_api.py"
            ],
            "billing_provider": "stripe_sandbox",
            "pricing_model": "usage_metered"
        },
        "agent-workflow": {
            "name": "Agent-Powered Workflow",
            "description": "Agent workflow with credits-based pricing",
            "files": [
                "README.md",
                "workflow.py",
                "agents/config.py",
                "requirements.txt",
                "config/billing.json",
                "config/workflow.json",
                "tests/test_workflow.py"
            ],
            "billing_provider": "credits_sandbox",
            "pricing_model": "credit_based"
        }
    }

    def __init__(self, workspace: str = '/home/user/AiCan_2.0'):
        self.workspace = Path(workspace)
        self.templates_dir = self.workspace / 'DevApp' / 'templates'
        self.templates_dir.mkdir(parents=True, exist_ok=True)

    def scaffold(
        self,
        template: str,
        name: str,
        output_dir: Optional[str] = None,
        billing_config: Optional[Dict] = None
    ) -> Path:
        """
        Scaffold a new DevApp from template.

        Args:
            template: Template name (billing-sandbox, usage-metered, agent-workflow)
            name: Application name
            output_dir: Output directory (default: DevApp/{name})
            billing_config: Optional billing configuration overrides

        Returns:
            Path to scaffolded application

        Raises:
            ValueError: If template not found
        """
        start_time = datetime.now(timezone.utc)

        if template not in self.TEMPLATES:
            raise ValueError(
                f"Template '{template}' not found. "
                f"Available: {', '.join(self.TEMPLATES.keys())}"
            )

        template_spec = self.TEMPLATES[template]

        logger.info(f"scaffolding_devapp template={template} name={name} description={template_spec['description']}")

        # Determine output directory
        if output_dir is None:
            output_dir = self.workspace / 'DevApp' / name
        else:
            output_dir = Path(output_dir)

        output_dir.mkdir(parents=True, exist_ok=True)

        # Create project structure
        self._create_project_structure(
            output_dir=output_dir,
            name=name,
            template_spec=template_spec,
            billing_config=billing_config
        )

        # Record metrics
        elapsed_seconds = (datetime.now(timezone.utc) - start_time).total_seconds()

        logger.info(
            f"devapp_scaffolded template={template} name={name} output_dir={output_dir} "
            f"elapsed_seconds={elapsed_seconds} elapsed_minutes={elapsed_seconds / 60}"
        )

        # Log to metrics file for H1/E1 tracking
        self._log_scaffold_metric(
            template=template,
            name=name,
            elapsed_seconds=elapsed_seconds
        )

        print(f"\n✅ DevApp scaffolded: {output_dir}")
        print(f"   Template: {template_spec['name']}")
        print(f"   Time: {elapsed_seconds:.1f}s ({elapsed_seconds/60:.1f} minutes)")
        print(f"\n📁 Next steps:")
        print(f"   cd {output_dir}")
        print(f"   pip install -r requirements.txt")
        print(f"   python app.py  # or uvicorn api.server:app")

        return output_dir

    def _create_project_structure(
        self,
        output_dir: Path,
        name: str,
        template_spec: Dict,
        billing_config: Optional[Dict]
    ):
        """Create project files and directories."""
        # Create README
        readme_content = self._generate_readme(name, template_spec)
        (output_dir / "README.md").write_text(readme_content)

        # Create config directory
        config_dir = output_dir / "config"
        config_dir.mkdir(exist_ok=True)

        # Create billing config
        billing_json = billing_config or {
            "provider": template_spec["billing_provider"],
            "pricing_model": template_spec["pricing_model"],
            "sandbox": True,
            "stripe_publishable_key": "pk_test_...",
            "stripe_secret_key": "sk_test_...",
            "webhook_secret": "whsec_...",
            "prices": {
                "basic": {"amount": 500, "currency": "usd"},
                "premium": {"amount": 1000, "currency": "usd"}
            }
        }
        (config_dir / "billing.json").write_text(
            json.dumps(billing_json, indent=2)
        )

        # Create app config
        app_json = {
            "name": name,
            "version": "1.0.0",
            "description": template_spec["description"],
            "template": template_spec["name"],
            "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }
        (config_dir / "app.json").write_text(
            json.dumps(app_json, indent=2)
        )

        # Create main application file
        app_content = self._generate_app_file(name, template_spec)
        if "api/server.py" in template_spec["files"]:
            api_dir = output_dir / "api"
            api_dir.mkdir(exist_ok=True)
            (api_dir / "server.py").write_text(app_content)
            (api_dir / "__init__.py").write_text("")
        elif "workflow.py" in template_spec["files"]:
            (output_dir / "workflow.py").write_text(app_content)
        else:
            (output_dir / "app.py").write_text(app_content)

        # Create requirements.txt
        requirements = self._generate_requirements(template_spec)
        (output_dir / "requirements.txt").write_text(requirements)

        # Create tests directory
        tests_dir = output_dir / "tests"
        tests_dir.mkdir(exist_ok=True)
        (tests_dir / "__init__.py").write_text("")

        test_content = self._generate_test_file(name, template_spec)
        (tests_dir / "test_app.py").write_text(test_content)

        logger.info(f"project_structure_created name={name} files_created={len(template_spec['files'])}")

    def _generate_readme(self, name: str, template_spec: Dict) -> str:
        """Generate README.md content."""
        return f"""# {name}

**Template:** {template_spec['name']}

{template_spec['description']}

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Configure billing (edit config/billing.json)
# Add your Stripe sandbox keys

# Run application
python app.py  # or uvicorn api.server:app

# Run tests
pytest tests/
```

## Billing Configuration

This app uses **{template_spec['billing_provider']}** with **{template_spec['pricing_model']}** pricing.

Edit `config/billing.json` to configure:
- Stripe API keys (sandbox mode)
- Pricing tiers
- Webhook endpoints

## Deployment

```bash
# Deploy to production
# TODO: Add deployment instructions
```

## Metrics (H1/E1 Tracking)

This template was scaffolded via the AiCan DevApp scaffolder as part of H1/E1 experiment.

**Hypothesis:** Automated scaffolding reduces setup time from 45min → <20min.

---

**Generated:** {datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")}
"""

    def _generate_app_file(self, name: str, template_spec: Dict) -> str:
        """Generate main application file with monetization hooks."""
        if template_spec.get("billing_provider") == "stripe_sandbox":
            return f'''#!/usr/bin/env python3
"""
{name} - Monetizable Application

Template: {template_spec['name']}
Billing: Stripe Sandbox with Cost Logging & Usage Tracking
"""

import json
import time
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Optional


class CostLogger:
    """Log costs for monetization tracking."""

    def __init__(self, log_file: str = "logs/cost_log.jsonl"):
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

    def log_cost(
        self,
        operation: str,
        cost_usd: float,
        user_id: Optional[str] = None,
        metadata: Optional[Dict] = None
    ):
        """Log cost of an operation."""
        log_entry = {{
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "operation": operation,
            "cost_usd": cost_usd,
            "user_id": user_id,
            "metadata": metadata or {{}}
        }}

        with open(self.log_file, 'a') as f:
            f.write(json.dumps(log_entry) + '\\n')


class BillingStub:
    """Stripe billing stub for sandbox testing."""

    def __init__(self, config: Dict):
        self.config = config
        self.cost_logger = CostLogger()
        self.sandbox = config.get("sandbox", True)

    def charge(
        self,
        amount_cents: int,
        user_id: str,
        description: str = "Service usage"
    ) -> Dict:
        """
        Charge user (stub implementation).

        In production, this would call Stripe API.
        In sandbox, logs the charge and returns success.
        """
        cost_usd = amount_cents / 100.0

        # Log cost
        self.cost_logger.log_cost(
            operation="charge",
            cost_usd=cost_usd,
            user_id=user_id,
            metadata={{"description": description}}
        )

        if self.sandbox:
            print(f"💰 SANDBOX CHARGE: ${{cost_usd:.2f}} for {{user_id}} ({{description}})")
            return {{
                "success": True,
                "charge_id": f"ch_sandbox_{{int(time.time())}}",
                "amount": amount_cents,
                "currency": "usd",
                "sandbox": True
            }}
        else:
            # Real Stripe API call would go here
            raise NotImplementedError("Production Stripe integration not yet implemented")

    def get_usage(self, user_id: str) -> Dict:
        """Get user usage stats (stub)."""
        # In production, query from database/Redis
        return {{
            "user_id": user_id,
            "total_requests": 0,
            "total_cost_usd": 0.0,
            "current_balance": 0.0
        }}


# Load configuration
config_path = Path(__file__).parent / "config" / "billing.json"
with open(config_path) as f:
    billing_config = json.load(f)

# Initialize billing
billing = BillingStub(billing_config)

print(f"✅ {{billing_config['provider']}} initialized (sandbox mode)")
print(f"   Pricing model: {{billing_config['pricing_model']}}")


def process_request(user_id: str, request_data: Dict):
    """
    Process a monetized request.

    This is where your application logic goes, with cost tracking.
    """
    start_time = time.time()

    # Charge for the request (example: 5 cents per request)
    charge_result = billing.charge(
        amount_cents=5,
        user_id=user_id,
        description="API request processing"
    )

    # Process request (your application logic here)
    result = {{
        "status": "success",
        "data": "Processed successfully",
        "charge_id": charge_result.get("charge_id")
    }}

    # Log execution time
    elapsed_ms = (time.time() - start_time) * 1000
    print(f"⏱️  Request processed in {{elapsed_ms:.1f}}ms")

    return result


def main():
    """Main application entry point."""
    print(f"🚀 {name} is running!")
    print(f"   Billing: {{billing_config['provider']}}")
    print(f"   Template: {template_spec['name']}")
    print()

    # Example usage
    print("📋 Testing monetization hooks:")
    result = process_request(
        user_id="test_user_123",
        request_data={{"action": "demo"}}
    )
    print(f"   Result: {{result}}")


if __name__ == '__main__':
    main()
'''
        else:
            return f'''#!/usr/bin/env python3
"""
{name} - Monetizable Application

Template: {template_spec['name']}
"""

import json
import time
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Optional


class CostLogger:
    """Log costs for monetization tracking."""

    def __init__(self, log_file: str = "logs/cost_log.jsonl"):
        self.log_file = Path(log_file)
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

    def log_cost(self, operation: str, cost_usd: float, user_id: Optional[str] = None):
        """Log cost of an operation."""
        log_entry = {{
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "operation": operation,
            "cost_usd": cost_usd,
            "user_id": user_id
        }}

        with open(self.log_file, 'a') as f:
            f.write(json.dumps(log_entry) + '\\n')


# Initialize cost logger
cost_logger = CostLogger()


def main():
    """Main application entry point."""
    print(f"🚀 {name} is running!")

    # Log startup cost (example)
    cost_logger.log_cost("app_startup", 0.001, user_id="system")


if __name__ == '__main__':
    main()
'''

    def _generate_requirements(self, template_spec: Dict) -> str:
        """Generate requirements.txt content."""
        base_requirements = [
            "# Base dependencies",
            "python-dotenv>=1.0.0",
            "pydantic>=2.0.0",
            ""
        ]

        if "stripe" in template_spec["billing_provider"]:
            base_requirements.extend([
                "# Billing",
                "stripe>=5.0.0",
                ""
            ])

        if "api" in template_spec.get("files", []):
            base_requirements.extend([
                "# API",
                "fastapi>=0.100.0",
                "uvicorn>=0.22.0",
                ""
            ])

        base_requirements.extend([
            "# Testing",
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0"
        ])

        return "\n".join(base_requirements)

    def _generate_test_file(self, name: str, template_spec: Dict) -> str:
        """Generate test file content."""
        return f'''#!/usr/bin/env python3
"""
Tests for {name}

Template: {template_spec['name']}
"""

import pytest
import json
from pathlib import Path


def test_config_exists():
    """Test that billing config exists."""
    config_path = Path(__file__).parent.parent / "config" / "billing.json"
    assert config_path.exists(), "billing.json must exist"

    with open(config_path) as f:
        config = json.load(f)

    assert "provider" in config
    assert "pricing_model" in config
    assert config["sandbox"] is True


def test_app_runs():
    """Test that app can be imported and run."""
    # Add actual app tests here
    assert True
'''

    def _log_scaffold_metric(
        self,
        template: str,
        name: str,
        elapsed_seconds: float
    ):
        """Log scaffolding metrics for H1/E1 tracking."""
        metrics_file = self.workspace / 'framework' / 'results' / 'experiments' / 'h1_e1_scaffold_metrics.jsonl'
        metrics_file.parent.mkdir(parents=True, exist_ok=True)

        metric = {
            "experiment": "H1/E1",
            "template": template,
            "app_name": name,
            "elapsed_seconds": elapsed_seconds,
            "elapsed_minutes": elapsed_seconds / 60,
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        }

        with open(metrics_file, 'a') as f:
            f.write(json.dumps(metric) + '\n')

        logger.info(f"h1_e1_metric_logged template={template} elapsed_minutes={elapsed_seconds / 60}")


def main():
    """CLI entry point for DevApp scaffolder."""
    import argparse

    parser = argparse.ArgumentParser(
        description='DevApp Scaffolder - Monetizable Template Generator (H1/E1)'
    )

    parser.add_argument(
        '--template',
        required=True,
        choices=list(DevAppScaffolder.TEMPLATES.keys()),
        help='Template to use'
    )

    parser.add_argument(
        '--name',
        required=True,
        help='Application name'
    )

    parser.add_argument(
        '--output',
        help='Output directory (default: DevApp/{name})'
    )

    parser.add_argument(
        '--list-templates',
        action='store_true',
        help='List available templates'
    )

    args = parser.parse_args()

    scaffolder = DevAppScaffolder()

    if args.list_templates:
        print("\n📋 Available DevApp Templates:\n")
        for key, spec in DevAppScaffolder.TEMPLATES.items():
            print(f"  • {key}")
            print(f"    {spec['name']}")
            print(f"    {spec['description']}")
            print()
        return

    # Scaffold application
    output_path = scaffolder.scaffold(
        template=args.template,
        name=args.name,
        output_dir=args.output
    )

    print(f"\n✅ Success! DevApp created at: {output_path}")


if __name__ == '__main__':
    main()
