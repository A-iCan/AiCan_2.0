#!/usr/bin/env python3
"""
Production API for OfferSlotEngine
Simple Flask API that exposes the working OfferSlotEngine to customers

Author: CC (Claude Code)
Date: 2025-11-16
"""

from flask import Flask, jsonify, request
from aican.monetization.offer_slots import OfferSlotEngine
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
engine = OfferSlotEngine()

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "alive",
        "component": "OfferSlotEngine",
        "slots_loaded": len(engine.slots)
    })

@app.route('/api/v1/offer', methods=['POST'])
def get_offer():
    """
    Get an offer for a specific slot and event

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
        "offer": {...} or null,
        "slot_id": "automation_run_success"
    }
    """
    try:
        data = request.json

        if not data:
            return jsonify({"error": "Request body required"}), 400

        slot_id = data.get('slot_id')
        event = data.get('event')
        context = data.get('context', {})

        if not slot_id or not event:
            return jsonify({
                "error": "Missing required fields: slot_id, event"
            }), 400

        offer = engine.get_offer(slot_id=slot_id, event=event, context=context)

        if offer:
            # Track impression
            user_id = context.get('user', {}).get('id')
            if user_id:
                engine.track_impression(slot_id, offer['variant_id'], user_id)

        return jsonify({
            "offer": offer,
            "slot_id": slot_id
        })

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Internal error: {e}")
        return jsonify({"error": "Internal server error"}), 500

@app.route('/api/v1/track/click', methods=['POST'])
def track_click():
    """
    Track when user clicks an offer

    Request body:
    {
        "slot_id": "automation_run_success",
        "variant_id": "variant_a",
        "user_id": "user_123"
    }
    """
    try:
        data = request.json
        slot_id = data.get('slot_id')
        variant_id = data.get('variant_id')
        user_id = data.get('user_id')

        if not all([slot_id, variant_id, user_id]):
            return jsonify({"error": "Missing required fields"}), 400

        engine.track_click(slot_id, variant_id, user_id)
        return jsonify({"status": "tracked"})

    except Exception as e:
        logger.error(f"Error tracking click: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/v1/track/dismiss', methods=['POST'])
def track_dismiss():
    """
    Track when user dismisses an offer

    Request body:
    {
        "slot_id": "automation_run_success",
        "variant_id": "variant_a",
        "user_id": "user_123"
    }
    """
    try:
        data = request.json
        slot_id = data.get('slot_id')
        variant_id = data.get('variant_id')
        user_id = data.get('user_id')

        if not all([slot_id, variant_id, user_id]):
            return jsonify({"error": "Missing required fields"}), 400

        engine.track_dismiss(slot_id, variant_id, user_id)
        return jsonify({"status": "tracked"})

    except Exception as e:
        logger.error(f"Error tracking dismiss: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/v1/track/conversion', methods=['POST'])
def track_conversion():
    """
    Track when user converts (subscribes/pays)

    Request body:
    {
        "slot_id": "automation_run_success",
        "variant_id": "variant_a",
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
            return jsonify({"error": "Missing required fields"}), 400

        engine.track_conversion(slot_id, variant_id, user_id, revenue, conversion_event)
        return jsonify({"status": "tracked", "revenue": revenue})

    except Exception as e:
        logger.error(f"Error tracking conversion: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/v1/slots', methods=['GET'])
def list_slots():
    """List all configured offer slots"""
    try:
        slots = engine.get_all_slots()
        return jsonify({
            "slots": slots,
            "count": len(slots)
        })
    except Exception as e:
        logger.error(f"Error listing slots: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    logger.info("Starting OfferSlotEngine Production API...")
    logger.info(f"Loaded {len(engine.slots)} offer slots")

    # Validate config on startup
    errors = engine.validate_config()
    if errors:
        logger.error(f"Configuration errors: {errors}")
        exit(1)

    logger.info("Configuration valid. Starting server on port 5000...")
    app.run(host='0.0.0.0', port=5000, debug=False)
