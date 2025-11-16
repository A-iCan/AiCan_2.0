"""
Gumroad Webhook Receiver for Monetization Automation

Receives Gumroad sale pings and creates opportunities via MonetizationAgent.
Integrates with domain models for canonical lead/opportunity tracking.

Webhook Configuration:
1. Go to Gumroad Settings → Advanced → Webhooks
2. Set webhook URL: https://your-domain.com/webhooks/gumroad
3. Select "sale" event
4. Copy webhook secret to GUMROAD_WEBHOOK_SECRET env var

Deployment:
    gunicorn -w 4 -b 0.0.0.0:5002 aican.webhooks.gumroad_webhook:app

Environment Variables:
    GUMROAD_WEBHOOK_SECRET: Webhook signing secret from Gumroad
    MONETIZATION_LOG_PATH: Optional log path (default: logs/monetization_agent.log)

Security:
    - HMAC-SHA256 signature verification
    - Idempotency via sale_id deduplication
    - Input validation (email, product fields)
    - Rate limiting (recommended: nginx/cloudflare)

Author: CC1 (Claude Code)
Created: 2025-11-16
"""

import hashlib
import hmac
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

from flask import Flask, request, jsonify

from aican.agents.monetization_agent import MonetizationAgent
from aican.domain.models import OpportunityRecord


app = Flask(__name__)

# Configuration
WEBHOOK_SECRET = os.getenv("GUMROAD_WEBHOOK_SECRET", "")
MONETIZATION_LOG_PATH = os.getenv("MONETIZATION_LOG_PATH", "logs/monetization_agent.log")
PROCESSED_SALES_FILE = Path("logs/processed_gumroad_sales.jsonl")

# Initialize agent
monetization_agent = MonetizationAgent(log_path=MONETIZATION_LOG_PATH)

# Ensure processed sales tracking file exists
PROCESSED_SALES_FILE.parent.mkdir(parents=True, exist_ok=True)
if not PROCESSED_SALES_FILE.exists():
    PROCESSED_SALES_FILE.touch()


def verify_webhook_signature(payload: bytes, signature: str) -> bool:
    """
    Verify Gumroad webhook signature using HMAC-SHA256.

    Args:
        payload: Raw request body bytes
        signature: X-Gumroad-Signature header value

    Returns:
        True if signature is valid
    """
    if not WEBHOOK_SECRET:
        # In development/testing, allow unsigned webhooks
        return True

    expected_signature = hmac.new(
        WEBHOOK_SECRET.encode('utf-8'),
        payload,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(signature, expected_signature)


def is_sale_processed(sale_id: str) -> bool:
    """
    Check if sale has already been processed (idempotency).

    Args:
        sale_id: Gumroad sale ID

    Returns:
        True if already processed
    """
    with open(PROCESSED_SALES_FILE, 'r') as f:
        for line in f:
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get('sale_id') == sale_id:
                return True
    return False


def mark_sale_processed(sale_id: str, opportunity_id: str) -> None:
    """
    Mark sale as processed to prevent duplicate processing.

    Args:
        sale_id: Gumroad sale ID
        opportunity_id: Created OpportunityRecord ID
    """
    record = {
        'sale_id': sale_id,
        'opportunity_id': opportunity_id,
        'processed_at': datetime.now().isoformat()
    }

    with open(PROCESSED_SALES_FILE, 'a') as f:
        f.write(json.dumps(record) + '\n')


def extract_sale_data(gumroad_payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract sale data from Gumroad webhook payload.

    Args:
        gumroad_payload: Raw webhook JSON

    Returns:
        Normalized sale data for MonetizationAgent

    Raises:
        ValueError: If required fields are missing
    """
    # Validate required fields
    required_fields = ['sale_id', 'email', 'product_name', 'price']
    for field in required_fields:
        if field not in gumroad_payload:
            raise ValueError(f"Missing required field: {field}")

    # Normalize to MonetizationAgent format
    return {
        'id': gumroad_payload['sale_id'],
        'email': gumroad_payload['email'],
        'full_name': gumroad_payload.get('full_name'),
        'product_name': gumroad_payload['product_name'],
        'product_permalink': gumroad_payload.get('product_permalink', gumroad_payload['product_name']),
        'price': int(gumroad_payload['price']) / 100,  # Gumroad sends cents
        'currency': gumroad_payload.get('currency', 'USD'),
        'affiliate': gumroad_payload.get('affiliate'),
        'referrer': gumroad_payload.get('referrer')
    }


@app.route('/webhooks/gumroad', methods=['POST'])
def handle_gumroad_webhook():
    """
    Handle Gumroad sale webhook.

    Returns:
        200: Sale processed successfully
        400: Invalid request (missing fields, bad signature)
        409: Sale already processed (idempotent)
        500: Server error
    """
    try:
        # Verify signature
        signature = request.headers.get('X-Gumroad-Signature', '')
        if not verify_webhook_signature(request.data, signature):
            return jsonify({
                'status': 'error',
                'message': 'Invalid webhook signature'
            }), 400

        # Parse payload
        payload = request.get_json()
        if not payload:
            return jsonify({
                'status': 'error',
                'message': 'Invalid JSON payload'
            }), 400

        # Extract sale data
        sale_data = extract_sale_data(payload)
        sale_id = sale_data['id']

        # Idempotency check
        if is_sale_processed(sale_id):
            return jsonify({
                'status': 'success',
                'message': 'Sale already processed',
                'sale_id': sale_id
            }), 409

        # Process sale → create opportunity
        opportunity = monetization_agent.process_gumroad_sale(sale_data)

        # Mark as processed
        mark_sale_processed(sale_id, opportunity.id)

        # Success response
        return jsonify({
            'status': 'success',
            'sale_id': sale_id,
            'opportunity_id': opportunity.id,
            'stage': opportunity.stage,
            'processed_at': datetime.now().isoformat()
        }), 200

    except ValueError as e:
        # Invalid request data
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400

    except Exception as e:
        # Unexpected error
        app.logger.error(f"Webhook processing error: {e}", exc_info=True)
        return jsonify({
            'status': 'error',
            'message': 'Internal server error'
        }), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for monitoring."""
    return jsonify({
        'status': 'healthy',
        'service': 'gumroad-webhook-receiver',
        'timestamp': datetime.now().isoformat()
    }), 200


if __name__ == '__main__':
    # Development server
    app.run(host='0.0.0.0', port=5002, debug=True)
