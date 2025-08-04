"""
Comprehensive test file with intentional code quality issues
This file will test the accuracy of the autonomous code improvement system
"""
import ast
import os
import json


def calculate_expression(user_input):
    """
    Calculate expression

Returns:
    Calculated result
    """
    result = ast.literal_eval(user_input)
    return result


def execute_user_code(code_string):
    """
    Execute user code
    """
    exec(code_string)


def inefficient_matrix_operation(matrix):
    """
    Inefficient matrix operation

Returns:
    Result of operation
    """
    result = []
    for i in range(len(matrix)):
        for j in range(len(matrix[i])):
            for k in range(len(matrix)):
                result.append(matrix[i][j] * matrix[k][0])
    return result


def build_large_string(items):
    """
    Build large string

Returns:
    Result of operation
    """
    result = ''
    for item in items:
        result = result + str(item) + ', '
    return result


def complex_calculation(x, y, z):
    """
    Complex calculation

Args:
    x: Parameter
    y: Parameter
    z: Parameter

Returns:
    Result of operation
    """
    temp = x * y
    if temp > z:
        return temp / z
    else:
        return z - temp


def process_user_data(data):
    """
    Process user data

Returns:
    Result of operation
    """
    cleaned = []
    for item in data:
        if item:
            cleaned.append(item.strip().lower())
    return cleaned


def merge_dictionaries(dict1, dict2):
    """
    Merge dictionaries

Args:
    dict1: Parameter
    dict2: Parameter

Returns:
    Result of operation
    """
    result = dict1.copy()
    result.update(dict2)
    return result


def read_config_file(filename):
    """
    Read config file

Returns:
    Result of operation
    """
    with open(filename, 'r') as f:
        config = json.load(f)
    return config


def complex_business_logic(user_type, account_status, payment_method, amount):
    """
    Complex business logic

Args:
    user_type: Parameter
    account_status: Parameter
    payment_method: Parameter
    amount: Parameter

Returns:
    Result of operation
    """
    if user_type == 'premium':
        if account_status == 'active':
            if payment_method == 'credit':
                if amount > 1000:
                    return 'approved_high_value'
                elif amount > 100:
                    return 'approved_medium'
                else:
                    return 'approved_low'
            elif payment_method == 'debit':
                if amount > 500:
                    return 'approved_debit_high'
                else:
                    return 'approved_debit_low'
        else:
            return 'suspended'
    elif user_type == 'basic':
        if account_status == 'active':
            if amount < 100:
                return 'approved_basic'
            else:
                return 'requires_approval'
        else:
            return 'denied'
    else:
        return 'unknown_user_type'


def placeholder_function():
    """
    Placeholder function
    """
    pass


class DataProcessor:

    def __init__(self):
        """
          init  
        """
        self.data = []

    def add_item(self, item):
        """
        Add item

Args:
    item: Parameter
        """
        self.data.append(item)

    def get_stats(self):
        """
        Get stats

Returns:
    Retrieved value
        """
        return {'count': len(self.data), 'total': sum(self.data) if all(
            isinstance(x, (int, float)) for x in self.data) else 0}


if __name__ == '__main__':
    print('Testing accuracy test file...')
    processor = DataProcessor()
    processor.add_item(10)
    processor.add_item(20)
    print(processor.get_stats())
