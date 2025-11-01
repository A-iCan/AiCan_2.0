To create a Python function for validating email addresses with regex that also handles edge cases and returns detailed validation results, you can follow the steps below. This function will use the `re` module for regex operations and will check for common criteria such as the presence of an "@" symbol, valid characters, domain name presence, and more. Let's also make sure to handle edge cases like overly long email addresses, missing domain parts, or invalid characters.

Here's a comprehensive function:

```python
import re


def validate_email(email):
    # Define the result dictionary
    result = {
        "is_valid": False,
        "email": email,
        "errors": []
    }

    # Email length check (standard max length is 254 characters)
    if len(email) > 254:
        result["errors"].append("Email is too long.")
        return result

    # Email basic regex validation
    pattern = re.compile(r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)")
    if not pattern.match(email):
        result["errors"].append("Email format is invalid.")
        return result

    # Splitting the email into local part and domain to further validate
    local_part, domain = email.rsplit('@', 1)

    # Local part length check (max 64 characters)
    if len(local_part) > 64:
        result["errors"].append("Local part of the email is too long.")
    
    # Domain length check (max 255 characters)
    if len(domain) > 255:
        result["errors"].append("Domain of the email is too long.")
    
    # Check if domain part contains at least one dot
    if '.' not in domain:
        result["errors"].append("Domain must contain at least one dot.")
    
    # Validate characters in local part
    if not re.match(r"^[a-zA-Z0-9_.+-]+$", local_part):
        result["errors"].append("Local part contains invalid characters.")
    
    # Validate characters in domain
    if not re.match(r"^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", domain):
        result["errors"].append("Domain contains invalid characters or format.")

    # If there are no errors, the email is valid
    if not result["errors"]:
        result["is_valid"] = True

    return result

# Example usage
email_to_test = "example@example.com"
validation_result = validate_email(email_to_test)
print(validation_result)
```

This function checks for the following:
- The overall length of the email is not more than 254 characters.
- The local part (before the "@") does not exceed 64 characters.
- The domain part (after the "@") does not exceed 255 characters.
- The email matches a basic pattern for valid email addresses.
- The local part contains only allowed characters.
- The domain part contains allowed characters and has at least one dot, with a valid TLD.

It returns a dictionary with a boolean `is_valid` flag, the original `email`, and a list of `errors` encountered during validation. If the `errors` list is empty, the email is considered valid.

Remember, even with rigorous regex checking, some invalid emails might pass through (and vice versa), and the ultimate test is sending a confirmation email to the address.