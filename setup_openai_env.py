#!/usr/bin/env python3
"""
Setup script for OpenAI environment configuration
"""

import os
import shutil
from pathlib import Path


def setup_openai_env():
    """Set up the .env file for OpenAI API key"""
    print("🔧 Setting up OpenAI Environment Configuration")
    print("=" * 50)

    # Check if .env file already exists
    env_file = Path(".env")
    template_file = Path(".env.template")

    if env_file.exists():
        print("✅ .env file already exists")

        # Check if OpenAI API key is configured
        with open(env_file, "r") as f:
            content = f.read()
            if "OPENAI_API_KEY=your_openai_key" in content:
                print("⚠️  OpenAI API key not configured in .env file")
                print("Please edit .env and set your OpenAI API key:")
                print("   OPENAI_API_KEY=sk-your-actual-api-key-here")
                return False
            elif "OPENAI_API_KEY=" in content:
                print("✅ OpenAI API key appears to be configured")
                return True
    else:
        # Copy template to .env
        if template_file.exists():
            shutil.copy(template_file, env_file)
            print("✅ Created .env file from template")
            print("⚠️  Please edit .env and set your OpenAI API key:")
            print("   OPENAI_API_KEY=sk-your-actual-api-key-here")
            return False
        else:
            print("❌ .env.template file not found")
            return False

    return True


def main():
    """Main setup function"""
    success = setup_openai_env()

    if success:
        print("\n✅ OpenAI environment is properly configured!")
        print("You can now run: python test_openai_update.py")
    else:
        print("\n📝 Next steps:")
        print("1. Edit .env file and add your OpenAI API key")
        print("2. Run: python test_openai_update.py")
        print("")
        print("💡 Get your OpenAI API key from: https://platform.openai.com/api-keys")


if __name__ == "__main__":
    main()
