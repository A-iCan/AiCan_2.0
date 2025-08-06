from typing import Any


# Sample code that could be improved
def find_max(numbers) -> Any:
    """
    Find max

Returns:
    Result of operation
    """
    max_num = numbers[0]
    for i in range(1, len(numbers)):
        if numbers[i] > max_num:
            max_num = numbers[i]
    return max_num

def count_items(items, target) -> Any:
    """
    Count items

Args:
    items: Parameter
    target: Parameter

Returns:
    Result of operation
    """
    count = 0
    for item in items:
        if item == target:
            count = count + 1
    return count
