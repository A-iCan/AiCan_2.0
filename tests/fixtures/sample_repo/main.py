#!/usr/bin/env python3
"""Sample application."""

def hello(name: str) -> str:
    """Return greeting."""
    return f"Hello, {name}!"

if __name__ == "__main__":
    print(hello("World"))
