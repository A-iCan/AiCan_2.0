#!/usr/bin/env python3
"""
Zero-Regression Test Suite
Automated regression prevention for ADSM framework
"""

import pytest
import json
import os
import time

class TestZeroRegression:
    """Automated regression prevention"""

    def test_adsm_framework_imports(self):
        """Core ADSM framework must import successfully"""
        from adsm_framework import ADSMFramework
        adsm = ADSMFramework()
        assert adsm is not None
        assert hasattr(adsm, 'generate_hypotheses')
        assert hasattr(adsm, 'rapid_test')
        assert hasattr(adsm, 'prune_or_keep')

    def test_parallel_experiments_imports(self):
        """Parallel experiments system must import successfully"""
        from parallel_experiments import ParallelExperiments
        pe = ParallelExperiments()
        assert pe is not None
        assert hasattr(pe, 'run_experiment')
        assert hasattr(pe, 'parallel_test')

    def test_hypothesis_generation(self):
        """Hypothesis generation must produce valid hypotheses"""
        import asyncio
        from adsm_framework import ADSMFramework

        async def run_test():
            adsm = ADSMFramework()
            hypotheses = await adsm.generate_hypotheses()
            assert len(hypotheses) > 0
            assert all('id' in h for h in hypotheses)
            assert all('name' in h for h in hypotheses)
            assert all('test' in h for h in hypotheses)
            return hypotheses

        hypotheses = asyncio.run(run_test())
        assert len(hypotheses) == 5  # Expected number of initial hypotheses

    def test_kio_decision_logic(self):
        """KIO decision thresholds must be correct"""
        import asyncio
        from adsm_framework import ADSMFramework

        async def run_test():
            adsm = ADSMFramework()
            # Test with known scores
            test_results = [
                ("H001", 0.8, True),   # Should KEEP (>= 0.7)
                ("H002", 0.5, True),   # Should INTEGRATE (0.4-0.69)
                ("H003", 0.2, False),  # Should OMIT (< 0.4)
            ]
            decisions = await adsm.prune_or_keep(test_results)
            assert "H001" in decisions["KEEP"]
            assert "H002" in decisions["INTEGRATE"]
            assert "H003" in decisions["OMIT"]
            return decisions

        decisions = asyncio.run(run_test())
        assert len(decisions["KEEP"]) == 1
        assert len(decisions["INTEGRATE"]) == 1
        assert len(decisions["OMIT"]) == 1

    def test_parallel_experiment_configuration(self):
        """Parallel experiments must generate all combinations"""
        from parallel_experiments import ParallelExperiments
        pe = ParallelExperiments()

        # Calculate expected combinations
        expected_count = (
            len(pe.experiments["email_style"]) *
            len(pe.experiments["pricing"]) *
            len(pe.experiments["ui_layout"]) *
            len(pe.experiments["ai_model"])
        )

        # Should be 3 * 3 * 3 * 3 = 81 combinations
        assert expected_count == 81

    def test_experiment_scoring(self):
        """Experiment scoring must return valid results"""
        from parallel_experiments import ParallelExperiments
        pe = ParallelExperiments()

        test_config = {
            "style": "formal",
            "price": 29,
            "ui": "simple",
            "model": "haiku"
        }

        result = pe.run_experiment(test_config)
        assert "config" in result
        assert "score" in result
        assert "time" in result
        assert 0 <= result["score"] <= 1
        assert result["time"] >= 0

    def test_performance_requirements(self):
        """ADSM operations must meet performance requirements"""
        import asyncio
        from adsm_framework import ADSMFramework

        async def run_test():
            adsm = ADSMFramework()
            start = time.time()
            hypotheses = await adsm.generate_hypotheses()
            latency = time.time() - start
            assert latency < 1.0  # Hypothesis generation must be fast
            return latency

        latency = asyncio.run(run_test())
        assert latency < 1.0

    def test_backwards_compatibility(self):
        """All core ADSM components must remain accessible"""
        from adsm_framework import ADSMFramework
        from parallel_experiments import ParallelExperiments

        # Verify core components exist
        adsm = ADSMFramework()
        assert hasattr(adsm, 'hypotheses')
        assert hasattr(adsm, 'results')
        assert hasattr(adsm, 'proven_features')
        assert hasattr(adsm, 'pruned')

        pe = ParallelExperiments()
        assert hasattr(pe, 'experiments')

# Run regression suite
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
