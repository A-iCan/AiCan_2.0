from typing import Any


def calculate_sum(numbers) -> Any:
    """
        Calculate sum

    Returns:
        Calculated result
    """
    total = 0
    for i in range(len(numbers)):
        total = total + numbers[i]
    return total


# This function could be improved
def process_data(data) -> Any:
    """
        Process data

    Returns:
        Result of operation
    """
    result = []
    for item in data:
        if item > 0:
            result.append(item * 2)
    return result
