"""
Webhook Receivers for Monetization Automation

Supported platforms:
- Gumroad (sales, refunds)
- Stripe (payments, subscriptions) - coming soon
- Lead forms (website captures) - coming soon

All webhook receivers integrate with MonetizationAgent and domain models.
"""

from .gumroad_webhook import app as gumroad_app

__all__ = ['gumroad_app']
