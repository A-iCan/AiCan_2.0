#!/usr/bin/env python3
"""
Test Suite for AVE Statistical Gate v24.1

Tests the zero-regression gate with various scenarios:
- Significant regressions (should block)
- Non-significant differences (should pass)
- Improvements (should pass)
- Edge cases (insufficient sample, missing data)
"""

import os
import sys
import json
import tempfile
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd


class TestStatGate:
    """Test suite for stat_gate.py"""
    
    def __init__(self):
        self.stat_gate_path = Path(__file__).parent / "stat_gate.py"
        self.tests_passed = 0
        self.tests_failed = 0
    
    def create_test_data(self, control_mean, treatment_mean, n=300, std=0.1):
        """Generate test data with specified means."""
        np.random.seed(42)
        control = np.random.normal(control_mean, std, n)
        treatment = np.random.normal(treatment_mean, std, n)
        
        df = pd.DataFrame({
            'arm': ['control'] * n + ['treatment'] * n,
            'metric': np.concatenate([control, treatment])
        })
        return df
    
    def run_gate(self, csv_path, min_n=300, alpha=0.01, min_effect=0.0, effect_direction="higher_is_better"):
        """Run stat_gate.py with test data."""
        env = os.environ.copy()
        env['RESULTS_CSV'] = str(csv_path)
        env['EXPERIMENT_MIN_SAMPLE'] = str(min_n)
        env['ALPHA_THRESHOLD'] = str(alpha)
        env['MIN_EFFECT_SIZE'] = str(min_effect)
        env['EFFECT_DIRECTION'] = effect_direction
        
        result = subprocess.run(
            [sys.executable, str(self.stat_gate_path)],
            env=env,
            capture_output=True,
            text=True
        )
        
        return result.returncode, result.stdout, result.stderr
    
    def test_significant_regression(self):
        """Test 1: Significant regression should BLOCK (exit 1)"""
        print("\n" + "=" * 60)
        print("TEST 1: Significant Regression (Should BLOCK)")
        print("=" * 60)
        
        # Create data: treatment mean < control mean (regression)
        df = self.create_test_data(control_mean=0.5, treatment_mean=0.3, n=300)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            df.to_csv(f.name, index=False)
            csv_path = f.name
        
        try:
            exit_code, stdout, stderr = self.run_gate(csv_path)
            
            print(f"Exit code: {exit_code}")
            print(f"Output:\n{stdout}")
            
            # Should block (exit 1)
            assert exit_code == 1, f"Expected exit 1 (block), got {exit_code}"
            assert "BLOCK MERGE" in stdout, "Expected BLOCK MERGE in output"
            
            print("✅ TEST 1 PASSED: Gate correctly blocks significant regression")
            self.tests_passed += 1
            
        except AssertionError as e:
            print(f"❌ TEST 1 FAILED: {e}")
            self.tests_failed += 1
        finally:
            os.unlink(csv_path)
    
    def test_no_regression(self):
        """Test 2: No regression should PASS (exit 0)"""
        print("\n" + "=" * 60)
        print("TEST 2: No Regression (Should PASS)")
        print("=" * 60)
        
        # Create data: treatment mean >= control mean (no regression)
        df = self.create_test_data(control_mean=0.5, treatment_mean=0.51, n=300)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            df.to_csv(f.name, index=False)
            csv_path = f.name
        
        try:
            exit_code, stdout, stderr = self.run_gate(csv_path)
            
            print(f"Exit code: {exit_code}")
            print(f"Output:\n{stdout}")
            
            # Should pass (exit 0)
            assert exit_code == 0, f"Expected exit 0 (pass), got {exit_code}"
            assert "PASS" in stdout, "Expected PASS in output"
            
            print("✅ TEST 2 PASSED: Gate correctly passes when no regression")
            self.tests_passed += 1
            
        except AssertionError as e:
            print(f"❌ TEST 2 FAILED: {e}")
            self.tests_failed += 1
        finally:
            os.unlink(csv_path)
    
    def test_improvement(self):
        """Test 3: Significant improvement should PASS (exit 0)"""
        print("\n" + "=" * 60)
        print("TEST 3: Significant Improvement (Should PASS)")
        print("=" * 60)
        
        # Create data: treatment mean > control mean (improvement)
        df = self.create_test_data(control_mean=0.3, treatment_mean=0.5, n=300)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            df.to_csv(f.name, index=False)
            csv_path = f.name
        
        try:
            exit_code, stdout, stderr = self.run_gate(csv_path)
            
            print(f"Exit code: {exit_code}")
            print(f"Output:\n{stdout}")
            
            # Should pass (exit 0)
            assert exit_code == 0, f"Expected exit 0 (pass), got {exit_code}"
            assert "PASS" in stdout, "Expected PASS in output"
            
            print("✅ TEST 3 PASSED: Gate correctly passes improvements")
            self.tests_passed += 1
            
        except AssertionError as e:
            print(f"❌ TEST 3 FAILED: {e}")
            self.tests_failed += 1
        finally:
            os.unlink(csv_path)
    
    def test_insufficient_sample(self):
        """Test 4: Insufficient sample should soft-skip (exit 0)"""
        print("\n" + "=" * 60)
        print("TEST 4: Insufficient Sample (Should SOFT-SKIP)")
        print("=" * 60)
        
        # Create data: only 10 samples per arm
        df = self.create_test_data(control_mean=0.5, treatment_mean=0.3, n=10)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            df.to_csv(f.name, index=False)
            csv_path = f.name
        
        try:
            exit_code, stdout, stderr = self.run_gate(csv_path)
            
            print(f"Exit code: {exit_code}")
            print(f"Output:\n{stdout}")
            
            # Should soft-skip (exit 0)
            assert exit_code == 0, f"Expected exit 0 (soft-skip), got {exit_code}"
            assert "NOT ENFORCED" in stdout or "Insufficient sample" in stdout, "Expected soft-skip message"
            
            print("✅ TEST 4 PASSED: Gate correctly soft-skips insufficient sample")
            self.tests_passed += 1
            
        except AssertionError as e:
            print(f"❌ TEST 4 FAILED: {e}")
            self.tests_failed += 1
        finally:
            os.unlink(csv_path)
    
    def test_effect_size_threshold(self):
        """Test 5: Small effect below threshold should PASS even if significant"""
        print("\n" + "=" * 60)
        print("TEST 5: Effect Below Threshold (Should PASS)")
        print("=" * 60)
        
        # Create data: small negative effect (below threshold)
        df = self.create_test_data(control_mean=0.500, treatment_mean=0.495, n=300)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            df.to_csv(f.name, index=False)
            csv_path = f.name
        
        try:
            # Set minimum effect size to 0.2 (Cohen's d)
            exit_code, stdout, stderr = self.run_gate(csv_path, min_effect=0.2)
            
            print(f"Exit code: {exit_code}")
            print(f"Output:\n{stdout}")
            
            # Should pass (exit 0) because effect is small
            assert exit_code == 0, f"Expected exit 0 (pass small effect), got {exit_code}"
            
            print("✅ TEST 5 PASSED: Gate correctly ignores small effects")
            self.tests_passed += 1
            
        except AssertionError as e:
            print(f"❌ TEST 5 FAILED: {e}")
            self.tests_failed += 1
        finally:
            os.unlink(csv_path)
    
    def test_output_format(self):
        """Test 6: Verify output JSON format"""
        print("\n" + "=" * 60)
        print("TEST 6: Output Format (JSON with all fields)")
        print("=" * 60)
        
        df = self.create_test_data(control_mean=0.5, treatment_mean=0.5, n=300)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            df.to_csv(f.name, index=False)
            csv_path = f.name
        
        try:
            exit_code, stdout, stderr = self.run_gate(csv_path)
            
            # Read output file
            output_path = Path("platform/validation/.gate_out.json")
            assert output_path.exists(), "Output file not created"
            
            with open(output_path) as f:
                result = json.load(f)
            
            # Verify all required fields
            required_fields = [
                'blocked', 'decision', 'pvalue', 'effect', 'cohens_d',
                'min_effect_size', 'effect_direction', 'confidence_interval',
                'n_control', 'n_treatment', 'test_used', 'version'
            ]
            
            for field in required_fields:
                assert field in result, f"Missing field: {field}"
            
            print(f"Output JSON:\n{json.dumps(result, indent=2)}")
            print("✅ TEST 6 PASSED: Output format correct with all fields")
            self.tests_passed += 1
            
        except AssertionError as e:
            print(f"❌ TEST 6 FAILED: {e}")
            self.tests_failed += 1
        finally:
            os.unlink(csv_path)
    
    def run_all(self):
        """Run all tests and report summary."""
        print("\n" + "=" * 60)
        print("AVE STATISTICAL GATE TEST SUITE v24.1")
        print("=" * 60)
        
        self.test_insufficient_sample()  # Should not block
        self.test_no_regression()  # Should pass
        self.test_improvement()  # Should pass
        self.test_effect_size_threshold()  # Should pass (small effect)
        self.test_significant_regression()  # Should block
        self.test_output_format()  # Should have all fields
        
        print("\n" + "=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        print(f"✅ Passed: {self.tests_passed}/6")
        print(f"❌ Failed: {self.tests_failed}/6")
        print("=" * 60)
        
        if self.tests_failed == 0:
            print("\n🎉 ALL TESTS PASSED - AVE v24.1 ready for production")
            return 0
        else:
            print(f"\n⚠️  {self.tests_failed} test(s) failed")
            return 1


if __name__ == "__main__":
    tester = TestStatGate()
    sys.exit(tester.run_all())

