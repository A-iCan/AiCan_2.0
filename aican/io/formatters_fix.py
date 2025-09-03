"""
Quick fix to add transform method to all formatters
"""

import sys
import re

# Read the file
with open("aican/io/formatters.py", "r") as f:
    content = f.read()

# Pattern to find formatter classes
class_pattern = r"(class \w+Formatter\(OutputFormatter\):.*?)(\n\nclass|\n\n# |\Z)"

# Transform method to add
transform_method = '''
    async def transform(self, data: Any, from_type: IOType, to_type: IOType) -> Any:
        """Transform data between types"""
        return data'''


# Function to add transform method if missing
def add_transform(match):
    class_content = match.group(1)
    next_section = match.group(2)

    # Check if transform method already exists
    if "async def transform" in class_content:
        return match.group(0)

    # Find last method in class
    method_matches = list(
        re.finditer(
            r"(\n    async def \w+.*?)(?=\n    async def|\n\nclass|\n\n# |\Z)",
            class_content,
            re.DOTALL,
        )
    )

    if method_matches:
        last_method_end = method_matches[-1].end()
        # Insert transform method after last method
        new_content = (
            class_content[:last_method_end]
            + transform_method
            + class_content[last_method_end:]
        )
        return new_content + next_section
    else:
        # No methods found, add after __init__
        init_match = re.search(
            r"(def __init__.*?)(?=\n    def|\n    async def|\n\nclass|\Z)",
            class_content,
            re.DOTALL,
        )
        if init_match:
            init_end = init_match.end()
            new_content = (
                class_content[:init_end] + transform_method + class_content[init_end:]
            )
            return new_content + next_section

    return match.group(0)


# Apply the fix
new_content = re.sub(class_pattern, add_transform, content, flags=re.DOTALL)

# Write back
with open("aican/io/formatters.py", "w") as f:
    f.write(new_content)

print("Fixed formatters.py - added transform methods")
