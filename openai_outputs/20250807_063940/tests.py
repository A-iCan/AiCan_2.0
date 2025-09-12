To comprehensively test the `validate_credit_card_number` function using `pytest`, we should consider the following scenarios:

1. **Correct Inputs**: Test with valid and invalid credit card numbers to check if the function correctly identifies them.
2. **Edge Cases**: Test with edge cases such as extremely short numbers, extremely long numbers, numbers that just barely pass or fail, and numbers with all the same digits.
3. **Error Handling**: Test with inputs that are not strings (e.g., integers, floats, None) and strings that contain non-numeric characters to ensure the function handles or raises appropriate errors.

Below are the pytest test cases covering these scenarios:

```python
import pytest
from your_module import (
    validate_credit_card_number,  # Adjust the import path as necessary
)


@pytest.mark.parametrize("card_number, expected", [
    ("4532015112830366", True),  # Valid Visa
    ("6011000990139424", True),  # Valid Discover
    ("378282246310005", True),   # Valid American Express
    ("5555555555554444", True),  # Valid MasterCard
    ("1234567890123456", False), # Invalid number
    ("0000000000000000", False), # Invalid: all zeros
    ("4111111111111111", True),  # Valid Visa
    ("4222222222222", True),     # Valid Visa (13 digits)
    ("371449635398431", True),   # Valid American Express
    ("30569309025904", True),    # Valid Diners Club
    ("3530111333300000", True),  # Valid JCB
    ("", False),                 # Invalid: Empty string
    ("1", False),                # Invalid: Too short
    ("123", False),              # Invalid: Too short and not valid
    ("99999999999999999999999999", False), # Invalid: Too long
])
def test_validate_credit_card_number(card_number, expected):
    if not validate_credit_card_number(card_number) == expected

@pytest.mark.parametrize("invalid_input", [
    1234567890123456,  # Integer
    4532.015112830366, # Float
    None,              # NoneType
    "4532-0151-1283-0366", # String with non-numeric characters
    "4532 0151 1283 0366", # String with spaces
])
def test_invalid_input_types(invalid_input):
    with pytest.raises(TypeError):  # Assuming the function should raise a TypeError for non-str inputs
        validate_credit_card_number(invalid_input)
```

### Notes:
- The `parametrize` decorator is used to run the same test function with multiple sets of inputs and expected outputs. This is ideal for testing our function across a variety of valid and invalid credit card numbers.
- The `test_invalid_input_types` function expects a `TypeError` to be raised for non-string inputs. If the original function does not raise this error for such cases, you might need to adjust the test or modify the function to handle these inputs appropriately.
- Remember to replace `from your_module import validate_credit_card_number` with the actual import statement that matches your project structure.
- These tests assume that the function is intended to only work with strings as input and that handling of non-string inputs (by either converting them to strings or raising an error) is part of the function's error handling strategy. Adjustments may be needed based on the specific requirements or expected behavior of your function.
