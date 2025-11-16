#!/usr/bin/env python3
"""
Monetization API Server - Production-ready Flask API for OfferSlotEngine

This server exposes the OfferSlotEngine functionality via REST API endpoints,
allowing clients to:
1. Evaluate and retrieve offers based on events and context
2. Track impressions, clicks, dismissals, and conversions
3. Validate offer slots configuration

Author: AiCan Monetization Team
Version: 1.0.0
Date: 2025-11-16
"""

from flask import Flask, jsonify, request
import os
import sys
import json
from datetime import datetime
from typing import Dict, Any

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from aican.monetization.offer_slots import OfferSlotEngine

app = Flask(__name__)

# Initialize the OfferSlotEngine
try:
    engine = OfferSlotEngine()
    print("✅ OfferSlotEngine initialized successfully")
except Exception as e:
    print(f"❌ Failed to initialize OfferSlotEngine: {e}")
    sys.exit(1)


@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "monetization-api",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat()
    }), 200


@app.route('/api/offer/evaluate', methods=['POST'])
def evaluate_offer():
    """
    Evaluate if an offer should be shown based on event and context.

    Request body:
    {
        "slot_id": "automation_run_success",
        "event": "automation_run_completed",
        "context": {
            "status": "success",
            "user": {
                "id": "user_123",
                "plan": "free",
                "automation_runs_count": 6
            }
        }
    }

    Response:
    {
        "offer": {
            "slot_id": "automation_run_success",
            "variant_id": "control",
            "offer_id": "upgrade_to_pro_automation_limit",
            "content": {...},
            "analytics": {...}
        },
        "show_offer": true
    }
    """
    try:
        data = request.json

        # Validate required fields
        if not data:
            return jsonify({"error": "Request body required"}), 400

        slot_id = data.get('slot_id')
        event = data.get('event')
        context = data.get('context', {})

        if not slot_id:
            return jsonify({"error": "slot_id is required"}), 400
        if not event:
            return jsonify({"error": "event is required"}), 400
        if not context.get('user', {}).get('id'):
            return jsonify({"error": "context.user.id is required"}), 400

        # Evaluate offer
        offer = engine.get_offer(slot_id, event, context)

        if offer:
            # Track impression automatically
            engine.track_impression(offer['slot_id'], offer['variant_id'], context['user']['id'])

            return jsonify({
                "offer": offer,
                "show_offer": True
            }), 200
        else:
            return jsonify({
                "offer": None,
                "show_offer": False,
                "reason": "Conditions not met"
            }), 200

    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


@app.route('/api/offer/click', methods=['POST'])
def track_click():
    """
    Track that a user clicked on an offer CTA.

    Request body:
    {
        "slot_id": "automation_run_success",
        "variant_id": "control",
        "user_id": "user_123"
    }
    """
    try:
        data = request.json

        slot_id = data.get('slot_id')
        variant_id = data.get('variant_id')
        user_id = data.get('user_id')

        if not all([slot_id, variant_id, user_id]):
            return jsonify({"error": "slot_id, variant_id, and user_id are required"}), 400

        engine.track_click(slot_id, variant_id, user_id)

        return jsonify({"status": "tracked"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/offer/dismiss', methods=['POST'])
def track_dismiss():
    """
    Track that a user dismissed an offer.

    Request body:
    {
        "slot_id": "automation_run_success",
        "variant_id": "control",
        "user_id": "user_123"
    }
    """
    try:
        data = request.json

        slot_id = data.get('slot_id')
        variant_id = data.get('variant_id')
        user_id = data.get('user_id')

        if not all([slot_id, variant_id, user_id]):
            return jsonify({"error": "slot_id, variant_id, and user_id are required"}), 400

        engine.track_dismiss(slot_id, variant_id, user_id)

        return jsonify({"status": "tracked"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/offer/conversion', methods=['POST'])
def track_conversion():
    """
    Track that a user converted after seeing an offer.

    Request body:
    {
        "slot_id": "automation_run_success",
        "variant_id": "control",
        "user_id": "user_123",
        "revenue": 99.00,
        "conversion_event": "subscription_created"
    }
    """
    try:
        data = request.json

        slot_id = data.get('slot_id')
        variant_id = data.get('variant_id')
        user_id = data.get('user_id')
        revenue = data.get('revenue', 0.0)
        conversion_event = data.get('conversion_event', 'conversion')

        if not all([slot_id, variant_id, user_id]):
            return jsonify({"error": "slot_id, variant_id, and user_id are required"}), 400

        engine.track_conversion(slot_id, variant_id, user_id, revenue, conversion_event)

        return jsonify({"status": "tracked"}), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/offer/slots', methods=['GET'])
def list_slots():
    """List all configured offer slots"""
    try:
        slots = engine.get_all_slots()
        return jsonify({
            "slots": slots,
            "count": len(slots)
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/offer/validate', methods=['GET'])
def validate_config():
    """Validate the offer slots configuration"""
    try:
        errors = engine.validate_config()

        if errors:
            return jsonify({
                "valid": False,
                "errors": errors
            }), 200
        else:
            return jsonify({
                "valid": True,
                "message": "Configuration is valid"
            }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('DEBUG', 'False').lower() == 'true'

    print(f"🚀 Starting Monetization API Server on port {port}")
    print(f"   Debug mode: {debug}")
    print(f"   Loaded {len(engine.slots)} offer slots")

    app.run(host='0.0.0.0', port=port, debug=debug)
