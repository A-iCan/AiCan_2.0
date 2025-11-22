#!/usr/bin/env python3
"""
STOP READING. START TYPING.
Simple first-sale generator. Run it, email the result.
"""
import sys


def the_simplest_possible_start():
    try:
        customer_email = input("Customer email: ").strip()
        their_need = input("What do they need: ").strip()
    except KeyboardInterrupt:
        print("\nAborted.")
        sys.exit(1)

    solution = f"""
Solution for {customer_email}:
I will {their_need} for $99.

Payment: https://paypal.me/your_username/99
"""
    print(solution)

    with open("first_sale.txt", "w") as f:
        f.write(solution)

    print("\n✅ Congratulations. You now have more working code than your entire repo.")
    print("📧 Email this to them NOW.")


if __name__ == "__main__":
    the_simplest_possible_start()


