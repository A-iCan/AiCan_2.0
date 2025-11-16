#!/usr/bin/env python3
"""
Production-ready Offer API Server
Uses the verified OfferSlotEngine to generate personalized offers
"""

from flask import Flask, jsonify, request
from datetime import datetime
from offer_slots import OfferSlotEngine
import json
import os
from pathlib import Path

app = Flask(__name__)

# Initialize engine with config
config_path = Path(__file__).parent.parent.parent / "config" / "offer_slots.json"
engine = OfferSlotEngine(str(config_path))

# Simple file-based persistence
DEALS_FILE = Path(__file__).parent / "active_deals.json"


def load_deals():
    """Load deals from file"""
    if DEALS_FILE.exists():
        with open(DEALS_FILE, 'r') as f:
            return json.load(f)
    return []


def save_deals(deals):
    """Save deals to file"""
    with open(DEALS_FILE, 'w') as f:
        json.dump(deals, f, indent=2)


@app.route('/api/offer/generate', methods=['POST'])
def generate_offer():
    """
    Generate personalized offer using OfferSlotEngine

    Request body:
    {
        "customer_id": "client_001",
        "slot_id": "automation_run_success",
        "event": "automation_run_completed",
        "context": {
            "status": "success",
            "automation_runs_count": 6
        }
    }
    """
    try:
        data = request.json
        customer_id = data.get('customer_id')
        slot_id = data.get('slot_id', 'automation_run_success')
        event = data.get('event', 'automation_run_completed')
        context_data = data.get('context', {})

        if not customer_id:
            return jsonify({"error": "customer_id is required"}), 400

        # Build context for OfferSlotEngine
        context = {
            "status": context_data.get("status", "success"),
            "user": {
                "id": customer_id,
                "plan": context_data.get("plan", "free"),
                "automation_runs_count": context_data.get("automation_runs_count", 5)
            }
        }

        # Get offer from engine
        offer = engine.get_offer(slot_id, event, context)

        if not offer:
            return jsonify({
                "message": "No offer available for this context",
                "customer_id": customer_id
            }), 404

        # Track impression
        engine.track_impression(offer["slot_id"], offer["variant_id"], customer_id)

        # Save to deals file
        deals = load_deals()
        deal = {
            'id': f"deal_{int(datetime.now().timestamp() * 1000)}",
            'customer_id': customer_id,
            'offer': offer,
            'created_at': datetime.now().isoformat(),
            'status': 'pending',
            'metadata': context_data
        }
        deals.append(deal)
        save_deals(deals)

        return jsonify(deal), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/deals', methods=['GET'])
def list_deals():
    """List all deals"""
    try:
        deals = load_deals()

        # Optional filtering by status
        status = request.args.get('status')
        if status:
            deals = [d for d in deals if d.get('status') == status]

        return jsonify({
            "total": len(deals),
            "deals": deals
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/deals/<deal_id>/click', methods=['POST'])
def track_click(deal_id):
    """Track when a user clicks on an offer"""
    try:
        deals = load_deals()
        deal = next((d for d in deals if d['id'] == deal_id), None)

        if not deal:
            return jsonify({"error": "Deal not found"}), 404

        # Track click in engine
        offer = deal['offer']
        customer_id = deal['customer_id']
        engine.track_click(offer["slot_id"], offer["variant_id"], customer_id)

        # Update deal status
        deal['status'] = 'clicked'
        deal['clicked_at'] = datetime.now().isoformat()
        save_deals(deals)

        return jsonify(deal)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/deals/<deal_id>/convert', methods=['POST'])
def track_conversion(deal_id):
    """Track when a deal converts to revenue"""
    try:
        data = request.json or {}
        revenue = data.get('revenue', 0)

        deals = load_deals()
        deal = next((d for d in deals if d['id'] == deal_id), None)

        if not deal:
            return jsonify({"error": "Deal not found"}), 404

        # Track conversion in engine
        offer = deal['offer']
        customer_id = deal['customer_id']
        engine.track_conversion(
            offer["slot_id"],
            offer["variant_id"],
            customer_id,
            revenue,
            "purchase_completed"
        )

        # Update deal status
        deal['status'] = 'converted'
        deal['converted_at'] = datetime.now().isoformat()
        deal['revenue'] = revenue
        save_deals(deals)

        return jsonify(deal)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/deals/<deal_id>/dismiss', methods=['POST'])
def track_dismiss(deal_id):
    """Track when a user dismisses an offer"""
    try:
        deals = load_deals()
        deal = next((d for d in deals if d['id'] == deal_id), None)

        if not deal:
            return jsonify({"error": "Deal not found"}), 404

        # Track dismissal in engine
        offer = deal['offer']
        customer_id = deal['customer_id']
        engine.track_dismiss(offer["slot_id"], offer["variant_id"], customer_id)

        # Update deal status
        deal['status'] = 'dismissed'
        deal['dismissed_at'] = datetime.now().isoformat()
        save_deals(deals)

        return jsonify(deal)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/health')
def health():
    """Health check endpoint"""
    try:
        # Verify engine is working
        slots = engine.get_all_slots()

        return jsonify({
            "status": "operational",
            "component": "OfferSlotEngine API",
            "version": "1.0",
            "timestamp": datetime.now().isoformat(),
            "slots_loaded": len(slots)
        })
    except Exception as e:
        return jsonify({
            "status": "error",
            "error": str(e)
        }), 500


@app.route('/api/slots')
def list_slots():
    """List all available offer slots"""
    try:
        slots = engine.get_all_slots()
        return jsonify({
            "total": len(slots),
            "slots": [
                {
                    "id": slot["id"],
                    "name": slot["name"],
                    "location": slot["location"],
                    "surface_type": slot["surface_type"],
                    "variants_count": len(slot["variants"])
                }
                for slot in slots
            ]
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    print("=" * 60)
    print("🚀 OfferSlot API Server Starting...")
    print("=" * 60)
    print(f"Health Check: http://localhost:5000/api/health")
    print(f"List Deals:    http://localhost:5000/api/deals")
    print(f"List Slots:    http://localhost:5000/api/slots")
    print(f"Generate Offer: POST http://localhost:5000/api/offer/generate")
    print("=" * 60)

    # Validate configuration on startup
    errors = engine.validate_config()
    if errors:
        print(f"❌ Configuration errors: {errors}")
        exit(1)
    else:
        print(f"✅ Loaded {len(engine.get_all_slots())} offer slots")

    print()
    app.run(host='0.0.0.0', port=5000, debug=True)
