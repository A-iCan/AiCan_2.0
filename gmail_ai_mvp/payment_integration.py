#!/usr/bin/env python3
"""
Payment Integration for Gmail AI MVP
Stripe & PayPal support
"""

import os
import stripe
from datetime import datetime

# Configure Stripe
stripe.api_key = os.getenv("STRIPE_API_KEY", "sk_test_...")


def create_stripe_checkout(customer_email, success_url, cancel_url):
    """Create Stripe checkout session for $49/month subscription"""
    try:
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': 'Gmail AI Pro',
                        'description': 'Unlimited AI-powered email generation • Professional emails in seconds',
                        'images': ['https://your-domain.com/logo.png'],  # Optional: Add your logo
                    },
                    'unit_amount': 4900,  # $49.00 in cents
                    'recurring': {
                        'interval': 'month'
                    }
                },
                'quantity': 1,
            }],
            mode='subscription',
            success_url=success_url,
            cancel_url=cancel_url,
            customer_email=customer_email,
            allow_promotion_codes=True,  # Enable discount codes
            billing_address_collection='auto',
            metadata={
                'product': 'gmail-ai-pro',
                'version': '1.0.0',
                'signup_date': datetime.now().isoformat()
            }
        )

        return {
            "success": True,
            "checkout_url": session.url,
            "session_id": session.id
        }

    except stripe.error.StripeError as e:
        return {
            "success": False,
            "error": str(e)
        }


def create_paypal_link(amount=49.00):
    """Generate PayPal payment link (simple approach)"""
    # For production, use PayPal SDK
    # This is a simple PayPal.me link approach

    paypal_username = "yourusername"  # Replace with your PayPal.me username

    return {
        "success": True,
        "payment_url": f"https://paypal.me/{paypal_username}/{amount}",
        "note": "After payment, email proof to support@yourapp.com for activation"
    }


def verify_payment(session_id):
    """Verify Stripe payment was successful"""
    try:
        session = stripe.checkout.Session.retrieve(session_id)

        return {
            "success": True,
            "payment_status": session.payment_status,
            "customer_email": session.customer_email,
            "subscription_id": session.subscription if session.subscription else None,
            "paid": session.payment_status == 'paid'
        }

    except stripe.error.StripeError as e:
        return {
            "success": False,
            "error": str(e)
        }


def cancel_subscription(subscription_id):
    """Cancel user subscription"""
    try:
        subscription = stripe.Subscription.cancel(subscription_id)

        return {
            "success": True,
            "status": subscription.status,
            "canceled_at": subscription.canceled_at
        }

    except stripe.error.StripeError as e:
        return {
            "success": False,
            "error": str(e)
        }


def get_subscription_status(subscription_id):
    """Get current subscription status"""
    try:
        subscription = stripe.Subscription.retrieve(subscription_id)

        return {
            "success": True,
            "status": subscription.status,
            "current_period_end": subscription.current_period_end,
            "cancel_at_period_end": subscription.cancel_at_period_end,
            "plan_amount": subscription.plan.amount / 100,  # Convert cents to dollars
            "plan_interval": subscription.plan.interval
        }

    except stripe.error.StripeError as e:
        return {
            "success": False,
            "error": str(e)
        }


# Demo/Test Code
if __name__ == "__main__":
    print("💳 Payment Integration Test\n")
    print("=" * 60)

    # Test 1: Create Stripe Checkout
    print("\n1️⃣  Create Stripe Checkout Session")
    print("-" * 60)

    checkout = create_stripe_checkout(
        customer_email="customer@example.com",
        success_url="http://localhost:5000/success",
        cancel_url="http://localhost:5000/cancel"
    )

    if checkout["success"]:
        print(f"✅ Checkout URL: {checkout['checkout_url']}")
        print(f"   Session ID: {checkout['session_id']}")
    else:
        print(f"❌ Error: {checkout['error']}")
        print("   (This is expected if STRIPE_API_KEY is not set)")

    # Test 2: PayPal Link
    print("\n2️⃣  Generate PayPal Payment Link")
    print("-" * 60)

    paypal = create_paypal_link(49.00)

    if paypal["success"]:
        print(f"✅ PayPal URL: {paypal['payment_url']}")
        print(f"   Note: {paypal['note']}")

    # Pricing Breakdown
    print("\n3️⃣  Pricing Breakdown")
    print("-" * 60)
    print("Customer Pays:     $49.00/month")
    print("Stripe Fee (2.9%): -$1.42")
    print("Stripe Fixed:      -$0.30")
    print("Avg API Cost:      -$2.00  (estimated 200 emails @ $0.01 each)")
    print("-" * 60)
    print("Your Profit:       $45.28/month per customer")
    print("\nBreak-even:        ~2 customers to cover server costs")
    print("Good margin:       10 customers = $452.80/month profit")
    print("Scale target:      100 customers = $4,528/month profit")

    print("\n" + "=" * 60)
    print("\n💡 Next Steps:")
    print("   1. Get Stripe API key: https://dashboard.stripe.com/apikeys")
    print("   2. Set up webhook for subscription events")
    print("   3. Create customer database to track subscriptions")
    print("   4. Add usage limits (e.g., 500 emails/month per user)")
