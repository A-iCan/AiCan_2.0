"""
Gumroad Webhook Handler for Payment Processing

Handles Gumroad webhook events:
- Purchase events (one-time and subscription)
- Subscription updates (tier changes)
- Refunds and cancellations
- License key generation and verification

HMAC signature verification ensures webhook authenticity.
"""

import os
import hmac
import hashlib
import json
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple, Set
import uuid
import logging
import threading

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
import httpx

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Gumroad webhook secret from environment
GUMROAD_WEBHOOK_SECRET = os.getenv("GUMROAD_WEBHOOK_SECRET", "").encode("utf-8")

if not GUMROAD_WEBHOOK_SECRET:
    logger.warning("GUMROAD_WEBHOOK_SECRET environment variable not set")
    # Don't exit - allow graceful degradation for testing


class EventDeduplicationStore:
    """
    Persistent event deduplication store to prevent webhook replay attacks.

    Maintains a time-windowed cache of processed event IDs with automatic
    expiration. In production, this should be backed by a database or Redis.
    """

    def __init__(self, ttl_seconds: int = 86400):  # 24 hours default
        """
        Initialize deduplication store.

        Args:
            ttl_seconds: Time-to-live for event entries (default: 24 hours)
        """
        self.ttl_seconds = ttl_seconds
        # Store: {event_id: timestamp_when_added}
        self.processed_events: Dict[str, datetime] = {}
        self._lock = threading.RLock()

    def is_duplicate(self, event_id: str) -> bool:
        """Check if event has been processed before."""
        with self._lock:
            if event_id not in self.processed_events:
                return False

            # Check if entry has expired
            added_at = self.processed_events[event_id]
            age_seconds = (datetime.utcnow() - added_at).total_seconds()

            if age_seconds > self.ttl_seconds:
                # Expired entry, remove it
                del self.processed_events[event_id]
                return False

            return True

    def mark_processed(self, event_id: str) -> None:
        """Mark an event as processed."""
        with self._lock:
            self.processed_events[event_id] = datetime.utcnow()
            # Clean up expired entries periodically
            self._cleanup_expired()

    def _cleanup_expired(self) -> None:
        """Remove expired entries from store."""
        now = datetime.utcnow()
        expired_ids = [
            eid for eid, timestamp in self.processed_events.items()
            if (now - timestamp).total_seconds() > self.ttl_seconds
        ]
        for eid in expired_ids:
            del self.processed_events[eid]

        if expired_ids:
            logger.info(f"Cleaned up {len(expired_ids)} expired webhook event IDs")


class GumroadWebhookHandler:
    """Handle Gumroad webhook events with signature verification."""

    def __init__(self, webhook_secret: bytes, dedup_store: Optional[EventDeduplicationStore] = None):
        """
        Initialize webhook handler.

        Args:
            webhook_secret: Gumroad webhook secret for HMAC verification
            dedup_store: Event deduplication store (creates new if not provided)
        """
        self.webhook_secret = webhook_secret
        # Use provided store or create new one for thread-safe replay protection
        self.dedup_store = dedup_store or EventDeduplicationStore()

    def verify_signature(self, payload: str, signature: str) -> bool:
        """
        Verify Gumroad webhook HMAC signature.

        Args:
            payload: Raw webhook payload string
            signature: HMAC signature from Gumroad header

        Returns:
            True if signature is valid, False otherwise
        """
        if not self.webhook_secret:
            logger.warning("Cannot verify signature: webhook secret not configured")
            return False

        expected_signature = hmac.new(
            self.webhook_secret,
            payload.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(expected_signature, signature)

    def parse_webhook_event(self, data: Dict) -> Tuple[str, Dict]:
        """
        Parse and validate webhook event data.

        Args:
            data: Webhook payload dictionary

        Returns:
            Tuple of (event_type, event_data)

        Raises:
            ValueError: If event data is invalid
        """
        event_type = data.get("type")
        if not event_type:
            raise ValueError("Missing event type in webhook payload")

        # Extract relevant fields based on event type
        if event_type == "purchase":
            event_data = {
                "id": data.get("id"),
                "product_id": data.get("product_id"),
                "customer_email": data.get("email"),
                "customer_name": data.get("full_name"),
                "price": float(data.get("price", 0)),
                "currency": data.get("currency"),
                "timestamp": datetime.utcnow().isoformat(),
            }
        elif event_type == "subscription_updated":
            event_data = {
                "id": data.get("id"),
                "subscription_id": data.get("subscription_id"),
                "customer_email": data.get("email"),
                "status": data.get("status"),  # active, cancelled, paused
                "tier": data.get("tier"),
                "timestamp": datetime.utcnow().isoformat(),
            }
        elif event_type == "refund":
            event_data = {
                "id": data.get("id"),
                "refunded_transaction_id": data.get("refunded_transaction_id"),
                "customer_email": data.get("email"),
                "amount": float(data.get("amount", 0)),
                "timestamp": datetime.utcnow().isoformat(),
            }
        else:
            raise ValueError(f"Unknown event type: {event_type}")

        return event_type, event_data

    def generate_license_key(self, customer_email: str, product_id: str) -> str:
        """
        Generate unique license key for customer.

        Args:
            customer_email: Customer email address
            product_id: Gumroad product ID

        Returns:
            Generated license key
        """
        # Generate unique license key using customer email and product ID
        key_material = f"{customer_email}:{product_id}:{uuid.uuid4()}"
        license_key = hashlib.sha256(key_material.encode()).hexdigest()[:32]
        return license_key.upper()

    async def handle_purchase_event(self, event_data: Dict) -> Dict:
        """
        Handle purchase event - create customer record and generate license.

        Args:
            event_data: Purchase event data

        Returns:
            Result dictionary with license key and confirmation
        """
        try:
            customer_email = event_data.get("customer_email")
            product_id = event_data.get("product_id")

            if not customer_email or not product_id:
                raise ValueError("Missing customer email or product ID")

            # Generate license key
            license_key = self.generate_license_key(customer_email, product_id)

            # Create customer record (would be stored in database)
            customer_record = {
                "email": customer_email,
                "name": event_data.get("customer_name"),
                "license_key": license_key,
                "product_id": product_id,
                "tier": "basic",  # Default tier for one-time purchases
                "created_at": datetime.utcnow().isoformat(),
                "active": True,
            }

            logger.info(f"Created customer record: {customer_email}")

            return {
                "success": True,
                "license_key": license_key,
                "customer_email": customer_email,
            }

        except Exception as e:
            logger.error(f"Error handling purchase event: {e}")
            raise

    async def handle_subscription_update(self, event_data: Dict) -> Dict:
        """
        Handle subscription update event - update tier and status.

        Args:
            event_data: Subscription update event data

        Returns:
            Result dictionary with confirmation
        """
        try:
            customer_email = event_data.get("customer_email")
            status = event_data.get("status")
            tier = event_data.get("tier", "basic")

            if not customer_email:
                raise ValueError("Missing customer email")

            # Update subscription status (would be stored in database)
            subscription_record = {
                "email": customer_email,
                "status": status,  # active, cancelled, paused
                "tier": tier,
                "updated_at": datetime.utcnow().isoformat(),
            }

            logger.info(f"Updated subscription for {customer_email}: {status}")

            return {
                "success": True,
                "customer_email": customer_email,
                "status": status,
            }

        except Exception as e:
            logger.error(f"Error handling subscription update: {e}")
            raise

    async def handle_refund_event(self, event_data: Dict) -> Dict:
        """
        Handle refund event - mark transaction as refunded.

        Args:
            event_data: Refund event data

        Returns:
            Result dictionary with confirmation
        """
        try:
            customer_email = event_data.get("customer_email")
            amount = event_data.get("amount")

            if not customer_email:
                raise ValueError("Missing customer email")

            # Process refund (would be stored in database)
            refund_record = {
                "email": customer_email,
                "amount": amount,
                "processed_at": datetime.utcnow().isoformat(),
                "status": "processed",
            }

            logger.info(f"Processed refund for {customer_email}: ${amount}")

            return {
                "success": True,
                "customer_email": customer_email,
                "amount": amount,
            }

        except Exception as e:
            logger.error(f"Error handling refund event: {e}")
            raise


# FastAPI app for webhook endpoint
app = FastAPI()
handler = GumroadWebhookHandler(GUMROAD_WEBHOOK_SECRET)


@app.post("/webhook")
async def gumroad_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Receive and process Gumroad webhook event.

    Args:
        request: FastAPI request object
        background_tasks: Background task queue

    Returns:
        JSON confirmation response
    """
    try:
        # Get raw body for signature verification
        body = await request.body()
        body_str = body.decode("utf-8")

        # Parse JSON
        try:
            data = json.loads(body_str)
        except json.JSONDecodeError:
            logger.error("Invalid JSON in webhook payload")
            raise HTTPException(status_code=400, detail="Invalid JSON")

        # Verify HMAC signature
        signature = request.headers.get("X-Gumroad-Signature", "")
        if not handler.verify_signature(body_str, signature):
            logger.warning("Invalid webhook signature")
            raise HTTPException(status_code=403, detail="Invalid signature")

        # Parse event
        try:
            event_type, event_data = handler.parse_webhook_event(data)
        except ValueError as e:
            logger.error(f"Error parsing webhook event: {e}")
            raise HTTPException(status_code=400, detail=str(e))

        # Prevent duplicate processing with persistent deduplication
        event_id = data.get("id")
        if not event_id:
            logger.error("Missing event ID in webhook payload")
            raise HTTPException(status_code=400, detail="Missing event ID")

        if handler.dedup_store.is_duplicate(event_id):
            logger.warning(f"Duplicate webhook event detected and blocked: {event_id}")
            return {"success": True, "duplicate": True}

        # Mark event as processed for future deduplication
        handler.dedup_store.mark_processed(event_id)

        # Handle event based on type
        if event_type == "purchase":
            result = await handler.handle_purchase_event(event_data)
        elif event_type == "subscription_updated":
            result = await handler.handle_subscription_update(event_data)
        elif event_type == "refund":
            result = await handler.handle_refund_event(event_data)
        else:
            logger.warning(f"Unhandled event type: {event_type}")
            result = {"success": True, "handled": False}

        # Queue any background tasks
        background_tasks.add_task(log_webhook_event, event_type, event_data)

        return {
            "success": True,
            "event_type": event_type,
            "result": result,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Webhook processing error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


async def log_webhook_event(event_type: str, event_data: Dict):
    """Log webhook event for auditing (background task)."""
    logger.info(f"Webhook event processed: {event_type} - {event_data.get('id')}")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "gumroad-webhook-handler",
        "timestamp": datetime.utcnow().isoformat(),
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
