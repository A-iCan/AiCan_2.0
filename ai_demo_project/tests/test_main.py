"""
Test suite for main module.
AI: Generate comprehensive test cases.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../src')))

import unittest
from main import process_data, calculate_metrics

class TestMain(unittest.TestCase):
    # TODO: AI - Add more test cases with edge cases
    
    def test_process_data(self):
        """Test data processing."""
        result = process_data([1, 2, 3])
        self.assertEqual(result, [2, 4, 6])
    
    def test_calculate_metrics(self):
        """Test metrics calculation."""
        result = calculate_metrics([10, 20, 30])
        self.assertEqual(result["total"], 60)
        self.assertEqual(result["average"], 20)

if __name__ == "__main__":
    unittest.main()
