"""
DevApp - Monetizable Application Templates

Provides scaffolding tools for creating monetizable DevApps with
pre-wired billing integration and standard project structure.

H1/E1 Experiment:
    Hypothesis: DevApp scaffolding reduces setup time from 45min → <20min
    Metrics: T_setup, N_scaffolds_per_week

Usage:
    from aican.devapp.scaffolder import DevAppScaffolder

    scaffolder = DevAppScaffolder()
    app_path = scaffolder.scaffold(
        template='billing-sandbox',
        name='my-monetizable-app'
    )
"""

from .scaffolder import DevAppScaffolder

__all__ = ['DevAppScaffolder']
