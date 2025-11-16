"""
TAA (Test-Assess-Act) System: Autonomous Improvement Infrastructure

This module implements the autonomous improvement loop:
1. TAA1stAgent calculates NNP scores from H59/H60 metrics
2. When NNP >= 0.70, automatically proposes improvements via PR
3. Integrates with scientific_notebook.db for persistence
"""

__version__ = "1.0.0"
