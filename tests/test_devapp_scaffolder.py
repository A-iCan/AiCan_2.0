#!/usr/bin/env python3
"""
Tests for DevApp Scaffolder (H1/E1)

Validates:
1. Template scaffolding works
2. Required files are created
3. Configuration is valid
4. Setup time is measured
"""

import pytest
import json
import tempfile
from pathlib import Path

from aican.devapp.scaffolder import DevAppScaffolder


@pytest.fixture
def scaffolder():
    """Create scaffolder instance with temp workspace."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield DevAppScaffolder(workspace=tmpdir)


def test_scaffold_billing_sandbox(scaffolder):
    """Test scaffolding billing-sandbox template."""
    with tempfile.TemporaryDirectory() as output_dir:
        app_path = scaffolder.scaffold(
            template='billing-sandbox',
            name='test-app',
            output_dir=output_dir
        )

        # Check that app was created
        assert app_path.exists()
        assert app_path.is_dir()

        # Check required files
        assert (app_path / 'README.md').exists()
        assert (app_path / 'app.py').exists()
        assert (app_path / 'requirements.txt').exists()
        assert (app_path / 'config' / 'billing.json').exists()
        assert (app_path / 'config' / 'app.json').exists()
        assert (app_path / 'tests' / 'test_app.py').exists()


def test_billing_config_valid(scaffolder):
    """Test that billing config is valid JSON with required fields."""
    with tempfile.TemporaryDirectory() as output_dir:
        app_path = scaffolder.scaffold(
            template='billing-sandbox',
            name='test-app',
            output_dir=output_dir
        )

        billing_config_path = app_path / 'config' / 'billing.json'
        with open(billing_config_path) as f:
            config = json.load(f)

        # Validate required fields
        assert 'provider' in config
        assert 'pricing_model' in config
        assert 'sandbox' in config
        assert config['sandbox'] is True
        assert 'prices' in config


def test_app_config_valid(scaffolder):
    """Test that app config is valid JSON with metadata."""
    with tempfile.TemporaryDirectory() as output_dir:
        app_path = scaffolder.scaffold(
            template='usage-metered',
            name='test-api',
            output_dir=output_dir
        )

        app_config_path = app_path / 'config' / 'app.json'
        with open(app_config_path) as f:
            config = json.load(f)

        # Validate metadata
        assert config['name'] == 'test-api'
        assert 'version' in config
        assert 'description' in config
        assert 'template' in config
        assert 'created_at' in config


def test_metrics_logged(scaffolder):
    """Test that H1/E1 metrics are logged."""
    with tempfile.TemporaryDirectory() as output_dir:
        app_path = scaffolder.scaffold(
            template='billing-sandbox',
            name='test-app',
            output_dir=output_dir
        )

        # Check metrics file exists
        metrics_file = Path(scaffolder.workspace) / 'framework' / 'results' / 'experiments' / 'h1_e1_scaffold_metrics.jsonl'
        assert metrics_file.exists()

        # Read last metric
        with open(metrics_file) as f:
            lines = f.readlines()
            last_metric = json.loads(lines[-1])

        assert last_metric['experiment'] == 'H1/E1'
        assert last_metric['template'] == 'billing-sandbox'
        assert last_metric['app_name'] == 'test-app'
        assert 'elapsed_seconds' in last_metric
        assert 'elapsed_minutes' in last_metric
        assert last_metric['elapsed_minutes'] < 1.0  # Should be fast in tests


def test_invalid_template_raises_error(scaffolder):
    """Test that invalid template raises ValueError."""
    with pytest.raises(ValueError, match="Template 'invalid' not found"):
        scaffolder.scaffold(
            template='invalid',
            name='test-app'
        )


def test_all_templates_work(scaffolder):
    """Test that all available templates can be scaffolded."""
    for template_name in DevAppScaffolder.TEMPLATES.keys():
        with tempfile.TemporaryDirectory() as output_dir:
            app_path = scaffolder.scaffold(
                template=template_name,
                name=f'test-{template_name}',
                output_dir=output_dir
            )

            assert app_path.exists()
            assert (app_path / 'README.md').exists()
            assert (app_path / 'config' / 'billing.json').exists()


def test_setup_time_under_target():
    """
    H1/E1 Acceptance Test: Setup time should be < 20 minutes.

    In practice, scaffolding should take < 1 second.
    This test validates the metric is being tracked.
    """
    with tempfile.TemporaryDirectory() as workspace:
        scaffolder = DevAppScaffolder(workspace=workspace)

        with tempfile.TemporaryDirectory() as output_dir:
            app_path = scaffolder.scaffold(
                template='billing-sandbox',
                name='acceptance-test-app',
                output_dir=output_dir
            )

            # Read metrics
            metrics_file = Path(workspace) / 'framework' / 'results' / 'experiments' / 'h1_e1_scaffold_metrics.jsonl'
            with open(metrics_file) as f:
                lines = f.readlines()
                last_metric = json.loads(lines[-1])

            # H1/E1 target: < 20 minutes
            # Actual: should be < 1 second for scaffolding
            assert last_metric['elapsed_minutes'] < 20.0, \
                f"Setup time {last_metric['elapsed_minutes']:.2f}min exceeds 20min target"

            # Practical target: < 1 second
            assert last_metric['elapsed_seconds'] < 60.0, \
                f"Scaffolding took {last_metric['elapsed_seconds']:.2f}s (should be near-instant)"
