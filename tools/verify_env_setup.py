#!/usr/bin/env python3
"""
Verify .env file setup for OpenAI integration
"""

import os
from pathlib import Path

from dotenv import load_dotenv


def verify_env_setup():
    """Verify that the .env file is properly configured"""
    print("🔍 Verifying Environment Setup")
    print("=" * 40)

    # Load .env file
    load_dotenv()

    # Check if .env file exists
    env_file = Path(".env")
    if not env_file.exists():
        print("❌ .env file not found")
        print("Run: python setup_openai_env.py")
        return False

    print("✅ .env file found")

    # Check OpenAI API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ OPENAI_API_KEY not found in .env file")
        return False

    if api_key == "your_openai_key":
        print("⚠️  OPENAI_API_KEY not configured (still using placeholder)")
        print("Please edit .env file and set your actual API key")
        return False

    if not api_key.startswith("sk-"):
        print("⚠️  OPENAI_API_KEY format appears invalid")
        print("API key should start with 'sk-'")
        return False

    print("✅ OPENAI_API_KEY configured")
    print(f"   Key format: {api_key[:7]}...{api_key[-4:]}")

    # Check other important environment variables
    env_vars = {
        "DEFAULT_OPENAI_MODEL": "gpt-4o-mini",
        "DEFAULT_TEMPERATURE": "0.7",
        "DEFAULT_MAX_TOKENS": "4000",
    }

    print("\n📋 Environment Configuration:")
    for var, default in env_vars.items():
        value = os.getenv(var, default)
        print(f"   {var}: {value}")

    return True


def main():
    """Main verification function"""
    success = verify_env_setup()

    if success:
        print("\n✅ Environment setup verified successfully!")
        print("You can now run: python test_openai_update.py")
    else:
        print("\n❌ Environment setup needs attention")
        print("Please configure your .env file properly")


if __name__ == "__main__":
    main()
