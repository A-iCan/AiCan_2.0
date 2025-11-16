#!/usr/bin/env python3
"""
Production API for OfferSlotEngine (FastAPI version)
Simple FastAPI implementation that exposes the working OfferSlotEngine to customers

Author: CC (Claude Code)
Date: 2025-11-16
Framework: FastAPI (already in requirements.txt)
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
import sys
from pathlib import Path
import logging

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from aican.monetization.offer_slots import OfferSlotEngine

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="AiCan Offer Engine API",
    description="Production API for OfferSlotEngine - Generate personalized monetization offers",
    version="1.0.0"
)

# Initialize engine
engine = OfferSlotEngine()


# Pydantic models for request validation
class OfferRequest(BaseModel):
    slot_id: str
    event: str
    context: Dict[str, Any] = {}


class TrackingRequest(BaseModel):
    slot_id: str
    variant_id: str
    user_id: str


class ConversionRequest(BaseModel):
    slot_id: str
    variant_id: str
    user_id: str
    revenue: float = 0.0
    conversion_event: str = "conversion"


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "service": "AiCan Offer Engine API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "health": "/health",
            "offer": "POST /api/v1/offer",
            "track_click": "POST /api/v1/track/click",
            "track_dismiss": "POST /api/v1/track/dismiss",
            "track_conversion": "POST /api/v1/track/conversion",
            "list_slots": "GET /api/v1/slots"
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "alive",
        "component": "OfferSlotEngine",
        "slots_loaded": len(engine.slots),
        "framework": "FastAPI"
    }


@app.post("/api/v1/offer")
async def get_offer(request: OfferRequest):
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
        offer = engine.get_offer(
            slot_id=request.slot_id,
            event=request.event,
            context=request.context
        )

        if offer:
            # Track impression
            user_id = request.context.get('user', {}).get('id')
            if user_id:
                engine.track_impression(request.slot_id, offer['variant_id'], user_id)

        return {
            "offer": offer,
            "slot_id": request.slot_id
        }

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Internal error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/api/v1/track/click")
async def track_click(request: TrackingRequest):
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
        engine.track_click(request.slot_id, request.variant_id, request.user_id)
        return {"status": "tracked"}
    except Exception as e:
        logger.error(f"Error tracking click: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/track/dismiss")
async def track_dismiss(request: TrackingRequest):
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
        engine.track_dismiss(request.slot_id, request.variant_id, request.user_id)
        return {"status": "tracked"}
    except Exception as e:
        logger.error(f"Error tracking dismiss: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/track/conversion")
async def track_conversion(request: ConversionRequest):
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
        engine.track_conversion(
            request.slot_id,
            request.variant_id,
            request.user_id,
            request.revenue,
            request.conversion_event
        )
        return {"status": "tracked", "revenue": request.revenue}
    except Exception as e:
        logger.error(f"Error tracking conversion: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/slots")
async def list_slots():
    """List all configured offer slots"""
    try:
        slots = engine.get_all_slots()
        return {
            "slots": slots,
            "count": len(slots)
        }
    except Exception as e:
        logger.error(f"Error listing slots: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == '__main__':
    import uvicorn

    logger.info("Starting OfferSlotEngine Production API (FastAPI)...")
    logger.info(f"Loaded {len(engine.slots)} offer slots")

    # Validate config on startup
    errors = engine.validate_config()
    if errors:
        logger.error(f"Configuration errors: {errors}")
        exit(1)

    logger.info("Configuration valid. Starting server on port 8000...")
    uvicorn.run(app, host='0.0.0.0', port=8000, log_level="info")
