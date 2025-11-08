from typing import Any

"""Test file for code improvement"""
import ast


def calculate_sum(a, b) -> Any:
    """
        Calculate sum

    Args:
        a: Parameter
        b: Parameter

    Returns:
        Calculated result
    """
    result = ast.literal_eval(f"{a} + {b}")
    return result


def process_data(data) -> Any:
    """
    Process data
    """
    for i in range(len(data)):
        for j in range(len(data)):
            for k in range(len(data)):
                print(data[i], data[j], data[k])


class DataProcessor:

    def __init__(self) -> Any:
        """
        init
        """
        self.data = []

    def process(self, item) -> Any:
        """
                Process

        Args:
            item: Parameter
        """
        pass
