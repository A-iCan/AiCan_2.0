#!/usr/bin/env python3
"""
Stripe Payment Integration for MergeProof Service

Enables one-time audit payments and subscription-based SDK access.
"""

import asyncio
import json
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timezone

import stripe
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# Initialize Stripe (API key from environment)
stripe.api_key = None  # Will be set from config/env at runtime


class PaymentRequest(BaseModel):
    """Request for payment processing."""

    customer_email: str = Field(..., description="Customer email")
    customer_name: str = Field(..., description="Customer name")
    audit_type: str = Field(..., description="Type of audit (manual|sdk_bulk)")
    amount_cents: int = Field(..., description="Amount in cents (e.g., 250000 for $2,500)")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Custom metadata")


class PaymentIntent(BaseModel):
    """Payment intent response."""

    client_secret: str = Field(..., description="Stripe client secret")
    payment_intent_id: str = Field(..., description="Stripe payment intent ID")
    amount_cents: int = Field(..., description="Amount in cents")
    customer_email: str = Field(..., description="Customer email")
    status: str = Field(..., description="Payment status")
    created_at: str = Field(..., description="Creation timestamp")


class StripePaymentGateway:
    """
    Stripe payment gateway for MergeProof.

    Handles:
    - Payment intent creation
    - Webhook verification and processing
    - Invoice generation
    - Subscription management (future)
    """

    def __init__(self, api_key: str):
        """Initialize gateway with Stripe API key."""
        stripe.api_key = api_key
        self.webhook_secret = None
        logger.info("Stripe Payment Gateway initialized")

    async def create_payment_intent(
        self,
        request: PaymentRequest
    ) -> PaymentIntent:
        """
        Create a Stripe payment intent for audit payment.

        Args:
            request: Payment request details

        Returns:
            PaymentIntent with client secret for frontend

        Raises:
            stripe.error.InvalidRequestError: If Stripe request fails
        """
        try:
            # Create payment intent
            intent = stripe.PaymentIntent.create(
                amount=request.amount_cents,
                currency="usd",
                description=f"MergeProof {request.audit_type} audit",
                receipt_email=request.customer_email,
                metadata={
                    "customer_email": request.customer_email,
                    "customer_name": request.customer_name,
                    "audit_type": request.audit_type,
                    **request.metadata
                }
            )

            logger.info(
                f"Payment intent created: {intent.id} for {request.customer_email}"
            )

            return PaymentIntent(
                client_secret=intent.client_secret,
                payment_intent_id=intent.id,
                amount_cents=request.amount_cents,
                customer_email=request.customer_email,
                status=intent.status,
                created_at=datetime.now(timezone.utc).isoformat()
            )

        except stripe.error.InvalidRequestError as e:
            logger.error(f"Invalid Stripe request: {e}")
            raise
        except stripe.error.AuthenticationError as e:
            logger.error(f"Stripe authentication failed: {e}")
            raise
        except Exception as e:
            logger.error(f"Stripe payment intent creation failed: {e}")
            raise

    async def handle_webhook(
        self,
        body: bytes,
        signature: str,
        webhook_secret: str
    ) -> Optional[Dict[str, Any]]:
        """
        Process Stripe webhook event.

        Args:
            body: Raw webhook body
            signature: Stripe signature header
            webhook_secret: Webhook signing secret

        Returns:
            Event data if successful, None if signature invalid

        Raises:
            ValueError: If webhook verification fails
        """
        try:
            # Verify webhook signature
            event = stripe.Webhook.construct_event(
                body, signature, webhook_secret
            )
        except ValueError as e:
            logger.error(f"Invalid webhook signature: {e}")
            raise
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Webhook signature verification failed: {e}")
            raise

        # Handle specific events
        if event["type"] == "payment_intent.succeeded":
            return await self._handle_payment_success(event["data"]["object"])
        elif event["type"] == "payment_intent.payment_failed":
            return await self._handle_payment_failed(event["data"]["object"])
        elif event["type"] == "charge.refunded":
            return await self._handle_refund(event["data"]["object"])

        logger.info(f"Unhandled webhook event: {event['type']}")
        return None

    async def _handle_payment_success(self, payment_intent) -> Dict[str, Any]:
        """Handle successful payment."""
        audit_id = payment_intent.metadata.get("audit_id", "unknown")
        customer_email = payment_intent.metadata.get("customer_email")
        customer_name = payment_intent.metadata.get("customer_name", "Customer")

        logger.info(
            f"Payment succeeded for {customer_email}: {payment_intent.id}"
        )

        # Generate invoice for completed payment
        invoice_data = await self.generate_invoice(
            payment_intent_id=payment_intent.id,
            audit_details={
                "audit_type": payment_intent.metadata.get("audit_type", "manual"),
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "scope": "Code quality audit and CI/CD recommendations"
            }
        )

        # TODO: Trigger actual audit execution
        # TODO: Send confirmation email with invoice

        return {
            "status": "success",
            "payment_intent_id": payment_intent.id,
            "audit_id": audit_id,
            "customer_email": customer_email,
            "customer_name": customer_name,
            "amount_cents": payment_intent.amount,
            "invoice_id": invoice_data["invoice_id"],
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    async def _handle_payment_failed(self, payment_intent) -> Dict[str, Any]:
        """Handle failed payment."""
        customer_email = payment_intent.metadata.get("customer_email")

        logger.warning(
            f"Payment failed for {customer_email}: {payment_intent.id}"
        )

        # TODO: Send failure notification email

        return {
            "status": "failed",
            "payment_intent_id": payment_intent.id,
            "customer_email": customer_email,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    async def _handle_refund(self, charge) -> Dict[str, Any]:
        """Handle refund."""
        logger.info(f"Refund processed: {charge.id}")

        # TODO: Update audit record (mark as refunded)
        # TODO: Send refund notification

        return {
            "status": "refunded",
            "charge_id": charge.id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    async def generate_invoice(
        self,
        payment_intent_id: str,
        audit_details: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate invoice for completed audit.

        Args:
            payment_intent_id: Stripe payment intent ID
            audit_details: Details about the audit performed

        Returns:
            Invoice document metadata
        """
        try:
            intent = stripe.PaymentIntent.retrieve(payment_intent_id)

            invoice_data = {
                "invoice_id": f"INV-{payment_intent_id[:12].upper()}",
                "customer_email": intent.metadata.get("customer_email"),
                "customer_name": intent.metadata.get("customer_name"),
                "audit_type": intent.metadata.get("audit_type"),
                "amount_cents": intent.amount,
                "amount_dollars": intent.amount / 100,
                "audit_details": audit_details,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "payment_intent_id": payment_intent_id
            }

            logger.info(f"Invoice generated: {invoice_data['invoice_id']}")

            return invoice_data

        except stripe.error.InvalidRequestError as e:
            logger.error(f"Failed to retrieve payment intent: {e}")
            raise


# FastAPI integration helpers
async def create_payment_endpoint(
    request: PaymentRequest,
    gateway: StripePaymentGateway
) -> Dict[str, Any]:
    """Create payment intent for FastAPI endpoint."""
    intent = await gateway.create_payment_intent(request)
    return {
        "status": "success",
        "client_secret": intent.client_secret,
        "payment_intent_id": intent.payment_intent_id,
        "amount_cents": intent.amount_cents
    }


async def handle_webhook_endpoint(
    body: bytes,
    signature: str,
    webhook_secret: str,
    gateway: StripePaymentGateway
) -> Dict[str, Any]:
    """Handle Stripe webhook for FastAPI endpoint."""
    try:
        result = await gateway.handle_webhook(body, signature, webhook_secret)
        return {
            "status": "success",
            "event_processed": result is not None,
            "data": result
        }
    except (ValueError, stripe.error.SignatureVerificationError) as e:
        logger.error(f"Webhook processing failed: {e}")
        return {
            "status": "error",
            "message": str(e)
        }
