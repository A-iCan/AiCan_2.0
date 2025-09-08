```python
def validate_credit_card_number(card_number: str) -> bool:
    """
    Validates a credit card number using the Luhn algorithm.

    The Luhn algorithm, also known as the "modulus 10" or "mod 10" algorithm, is a simple checksum formula used
    to validate a variety of identification numbers, especially credit card numbers. This function specifically
    checks if the provided credit card number is valid according to the Luhn algorithm.

    The validation process involves reversing the credit card number, doubling every second digit from the right,
    adjusting the doubled digits by subtracting 9 from any results that are greater than 9, summing all the digits,
    and finally, checking if the total sum is a multiple of 10.

    Args:
        card_number (str): The credit card number as a string.

    Returns:
        bool: True if the card number is valid according to the Luhn algorithm, False otherwise.

    Example:
        >>> validate_credit_card_number("4532015112830366")
        True
        >>> validate_credit_card_number("1234567890123456")
        False
    """
    # Reverse the credit card number and convert each digit to an integer
    digits = [int(d) for d in card_number][::-1]

    # Double every second digit from the right (starting from the rightmost digit)
    doubled_second_digits = [digit if index % 2 == 0 else digit * 2 for index, digit in enumerate(digits)]

    # Subtract 9 from numbers greater than 9 to ensure single-digit results
    adjusted_digits = [digit if digit <= 9 else digit - 9 for digit in doubled_second_digits]

    # Sum all the adjusted digits
    total = sum(adjusted_digits)

    # The credit card number is valid if the total modulo 10 is 0
    return total % 10 == 0

# Example usage
if __name__ == "__main__":
    card_number = "4532015112830366"  # This is a valid Visa test number
    is_valid = validate_credit_card_number(card_number)
    print(f"Is the credit card number {card_number} valid? {is_valid}")
```

This enhanced version of the `validate_credit_card_number` function includes comprehensive docstrings, type hints, and inline comments to explain the purpose and functionality of the code clearly. The example usage at the bottom demonstrates how to call the function and print the result, making it easy for users to test the function with different credit card numbers.
