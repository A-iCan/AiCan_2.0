#!/usr/bin/env python3
"""
Comprehensive test file with intentional code quality issues
This file will test the accuracy of the autonomous code improvement system
"""

import os
import json

# Security Issue 1: Using eval()
def calculate_expression(user_input):
    result = eval(user_input)  # SECURITY RISK: eval can execute arbitrary code
    return result

# Security Issue 2: Using exec()
def execute_user_code(code_string):
    exec(code_string)  # SECURITY RISK: exec can execute arbitrary code

# Performance Issue 1: Triple nested loops
def inefficient_matrix_operation(matrix):
    result = []
    for i in range(len(matrix)):
        for j in range(len(matrix[i])):
            for k in range(len(matrix)):  # PERFORMANCE: O(n³) complexity
                result.append(matrix[i][j] * matrix[k][0])
    return result

# Performance Issue 2: Inefficient string concatenation
def build_large_string(items):
    result = ""
    for item in items:  # PERFORMANCE: String concat in loop is inefficient
        result = result + str(item) + ", "
    return result

# Documentation Issue: Missing docstrings
def complex_calculation(x, y, z):
    temp = x * y
    if temp > z:
        return temp / z
    else:
        return z - temp

def process_user_data(data):
    cleaned = []
    for item in data:
        if item:
            cleaned.append(item.strip().lower())
    return cleaned

# Code Quality Issue: No type hints
def merge_dictionaries(dict1, dict2):
    result = dict1.copy()
    result.update(dict2)
    return result

# Error Handling Issue: No exception handling
def read_config_file(filename):
    with open(filename, 'r') as f:  # No error handling for file operations
        config = json.load(f)
    return config

# Complexity Issue: High cyclomatic complexity
def complex_business_logic(user_type, account_status, payment_method, amount):
    if user_type == "premium":
        if account_status == "active":
            if payment_method == "credit":
                if amount > 1000:
                    return "approved_high_value"
                elif amount > 100:
                    return "approved_medium"
                else:
                    return "approved_low"
            elif payment_method == "debit":
                if amount > 500:
                    return "approved_debit_high"
                else:
                    return "approved_debit_low"
        else:
            return "suspended"
    elif user_type == "basic":
        if account_status == "active":
            if amount < 100:
                return "approved_basic"
            else:
                return "requires_approval"
        else:
            return "denied"
    else:
        return "unknown_user_type"

# TODO: This function needs implementation
def placeholder_function():
    pass  # FIXME: Implement this function

class DataProcessor:
    def __init__(self):
        self.data = []
    
    # Missing docstring and type hints
    def add_item(self, item):
        self.data.append(item)
    
    def get_stats(self):
        return {
            "count": len(self.data),
            "total": sum(self.data) if all(isinstance(x, (int, float)) for x in self.data) else 0
        }

if __name__ == "__main__":
    # Test the functions with potentially dangerous inputs
    print("Testing accuracy test file...")
    
    # This would be dangerous with eval:
    # result = calculate_expression("__import__('os').system('ls')")
    
    processor = DataProcessor()
    processor.add_item(10)
    processor.add_item(20)
    print(processor.get_stats())