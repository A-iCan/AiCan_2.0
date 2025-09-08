#!/usr/bin/env python3
"""
Quick credential setup for email automation
Run this with your actual passwords as arguments
"""

import sys

import keyring


def setup_credentials(gmail_password, ohsu_password):
    """Setup credentials securely"""

    # Gmail setup
    keyring.set_password("gmail_automation", "theanhbach@gmail.com", gmail_password)
    print("✅ Gmail credentials stored")

    # OHSU setup
    keyring.set_password("ohsu_automation", "nguythe@ohsu.edu", ohsu_password)
    print("✅ OHSU credentials stored")

    print("\n🚀 Credentials setup complete!")
    print("Next steps:")
    print("1. python3 automated_email_processor.py --setup-test")
    print("2. python3 automated_email_processor.py --run-once")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(
            "Usage: python3 quick_credential_setup.py <gmail_app_password> <ohsu_password>"
        )
        print("\nExample:")
        print(
            "python3 quick_credential_setup.py 'abcd efgh ijkl mnop' 'your_ohsu_password'"
        )
        print("\nGmail App Password:")
        print("1. Go to myaccount.google.com/apppasswords")
        print("2. Generate password for 'Mail'")
        print("3. Use the 16-character code")
        sys.exit(1)

    gmail_pwd = sys.argv[1]
    ohsu_pwd = sys.argv[2]

    setup_credentials(gmail_pwd, ohsu_pwd)
