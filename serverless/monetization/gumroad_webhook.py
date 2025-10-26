"""
Gumroad Webhook Handler for AiCan Monetization

This serverless function handles Gumroad sale webhooks and posts
telemetry to the message bus for tracking and analytics.

Deployment:
- Vercel: Deploy as serverless function
- ngrok: For local testing, expose with ngrok http 3000
- Gumroad: Configure webhook URL in product settings

Security:
- Validates webhook signature (if configured)
- Sanitizes customer data (hash email, no PII to bus)
- Rate limiting recommended in production

Environment Variables:
- GUMROAD_WEBHOOK_SECRET: Optional webhook signature validation
- AICAN_OUTBOX_PATH: Path to outbox (default: /Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl)
"""

import hashlib
import hmac
import json
import os
from datetime import datetime, timezone
from typing import Any, Dict

# Import outbox writer for posting to bus
try:
    from aican.agents.io.outbox_writer import write_to_outbox
    OUTBOX_AVAILABLE = True
except ImportError:
    OUTBOX_AVAILABLE = False
    print("[gumroad_webhook] WARNING: outbox_writer not available, using fallback")


def hash_email(email: str) -> str:
    """Hash email for privacy (SHA256)."""
    return hashlib.sha256(email.encode()).hexdigest()[:16]


def validate_signature(payload: str, signature: str, secret: str) -> bool:
    """
    Validate Gumroad webhook signature.
    
    Args:
        payload: Raw request body
        signature: X-Gumroad-Signature header value
        secret: Webhook secret from environment
    
    Returns:
        True if signature is valid, False otherwise
    """
    if not secret or not signature:
        return False
    
    expected = hmac.new(
        secret.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(expected, signature)


def fallback_write_to_outbox(message: Dict[str, Any]) -> bool:
    """
    Fallback outbox writer if module import fails.
    Uses direct file append with basic locking.
    """
    outbox_path = os.environ.get(
        "AICAN_OUTBOX_PATH",
        "/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl"
    )
    
    try:
        import fcntl
        with open(outbox_path, "a") as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            try:
                f.write(json.dumps(message) + "\n")
                f.flush()
                os.fsync(f.fileno())
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        return True
    except Exception as e:
        print(f"[gumroad_webhook] Fallback write error: {e}")
        return False


def handler(request):
    """
    Vercel/Flask-compatible handler for Gumroad webhooks.
    
    Expected Gumroad payload:
    {
      "seller_id": "...",
      "product_id": "...",
      "product_name": "AiCan License",
      "permalink": "aican-license",
      "email": "customer@example.com",
      "price": "2999",  // cents
      "currency": "usd",
      "sale_id": "...",
      "sale_timestamp": "2025-10-26T10:30:00Z",
      ...
    }
    """
    
    # Get webhook secret from environment
    webhook_secret = os.environ.get("GUMROAD_WEBHOOK_SECRET", "")
    
    # Parse request
    try:
        if hasattr(request, 'get_json'):
            # Flask/Vercel format
            payload = request.get_data(as_text=True)
            data = request.get_json()
        elif hasattr(request, 'json'):
            # Vercel format
            payload = json.dumps(request.json)
            data = request.json
        else:
            # Fallback
            data = request
            payload = json.dumps(data)
    except Exception as e:
        return {
            "statusCode": 400,
            "body": json.dumps({"error": "Invalid JSON payload", "detail": str(e)})
        }
    
    # Validate signature if secret is configured
    if webhook_secret:
        signature = (
            request.headers.get('X-Gumroad-Signature', '')
            if hasattr(request, 'headers') else ''
        )
        
        if not validate_signature(payload, signature, webhook_secret):
            print("[gumroad_webhook] ERROR: Invalid webhook signature")
            return {
                "statusCode": 401,
                "body": json.dumps({"error": "Invalid signature"})
            }
    
    # Extract sale data
    sale_data = {
        "event": "sale",
        "sale_id": data.get("sale_id", "unknown"),
        "product_id": data.get("product_id", "unknown"),
        "product_name": data.get("product_name", "unknown"),
        "permalink": data.get("permalink", "unknown"),
        "price_cents": int(data.get("price", 0)),
        "currency": data.get("currency", "usd").upper(),
        "customer_email_hash": hash_email(data.get("email", "")),
        "sale_timestamp": data.get("sale_timestamp", datetime.now(timezone.utc).isoformat()),
        "variants": data.get("variants", {}),
    }
    
    # Build telemetry message
    telemetry_message = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "message_type": "TELEMETRY",
        "agent_id": "gumroad_webhook",
        "correlation_id": f"sale-{sale_data['sale_id']}",
        "content": sale_data
    }
    
    # Write to outbox
    if OUTBOX_AVAILABLE:
        success = write_to_outbox(
            message_type="TELEMETRY",
            content=sale_data,
            agent_id="gumroad_webhook",
            correlation_id=f"sale-{sale_data['sale_id']}"
        )
    else:
        success = fallback_write_to_outbox(telemetry_message)
    
    if success:
        print(f"[gumroad_webhook] Sale recorded: {sale_data['sale_id']}")
        return {
            "statusCode": 200,
            "body": json.dumps({
                "status": "success",
                "sale_id": sale_data['sale_id'],
                "tracked": True
            })
        }
    else:
        print(f"[gumroad_webhook] ERROR: Failed to write sale to outbox")
        return {
            "statusCode": 500,
            "body": json.dumps({
                "status": "error",
                "sale_id": sale_data['sale_id'],
                "tracked": False
            })
        }


# For local testing
if __name__ == "__main__":
    # Simulate a Gumroad webhook payload
    test_payload = {
        "seller_id": "test_seller",
        "product_id": "aican_license_v1",
        "product_name": "AiCan Pro License",
        "permalink": "aican-pro",
        "email": "customer@example.com",
        "price": "2999",
        "currency": "usd",
        "sale_id": "test-sale-123",
        "sale_timestamp": datetime.now(timezone.utc).isoformat(),
    }
    
    class MockRequest:
        def __init__(self, data):
            self.json = data
            self.headers = {}
        
        def get_json(self):
            return self.json
        
        def get_data(self, as_text=False):
            return json.dumps(self.json) if as_text else self.json
    
    print("Testing Gumroad webhook handler...")
    result = handler(MockRequest(test_payload))
    print(f"Result: {result}")
