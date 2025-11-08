#!/usr/bin/env python3
"""
Test file for ChatGPT Work with Apps integration.

Instructions:
1. Open this file in VS Code
2. Open ChatGPT desktop app (Option + Space)
3. Ask ChatGPT to improve this code
4. Enable auto-apply to see direct edits
"""


from typing import Any


def calculate_fibonacci(n: int) -> int:
    """Calculate fibonacci number at position n using an optimized iterative approach."""
    if not isinstance(n, int):
        raise TypeError("Input must be an integer.")
    if n < 0:
        raise ValueError("Input must be a non-negative integer.")
    if n == 0:
        return 0
    elif n == 1:
        return 1
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, a + b
    return b


def main() -> None:
    # Test the fibonacci function
    for i in range(10):
        print(f"Fibonacci({i}) = {calculate_fibonacci(i)}")


if __name__ == "__main__":
    main()


# Unit tests
import unittest


class TestFibonacci(unittest.TestCase):
    def test_fibonacci_values(self):
        self.assertEqual(calculate_fibonacci(0), 0)
        self.assertEqual(calculate_fibonacci(1), 1)
        self.assertEqual(calculate_fibonacci(2), 1)
        self.assertEqual(calculate_fibonacci(5), 5)
        self.assertEqual(calculate_fibonacci(10), 55)

    def test_fibonacci_type_error(self):
        with self.assertRaises(TypeError):
            calculate_fibonacci("a")
        with self.assertRaises(TypeError):
            calculate_fibonacci(5.5)

    def test_fibonacci_value_error(self):
        with self.assertRaises(ValueError):
            calculate_fibonacci(-1)


if __name__ == "__main__":
    unittest.main(exit=False)

# TODO: Ask ChatGPT to:
# 1. Optimize this recursive function
# 2. Add error handling
# 3. Add type hints
# 4. Create unit tests
