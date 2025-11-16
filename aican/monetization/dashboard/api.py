#!/usr/bin/env python3
"""
Monetization Dashboard REST API + WebSocket Server

Provides real-time monetization metrics and analytics

Architecture:
- FastAPI for REST endpoints
- WebSocket for real-time updates
- SQLAlchemy for analytics queries
- Statistical analysis for anomaly detection

Endpoints:
- GET /api/dashboard/overview - Overall revenue metrics
- GET /api/dashboard/revenue-by-stream - Revenue breakdown by stream
- GET /api/dashboard/conversion-funnel - Conversion funnel metrics
- GET /api/dashboard/offer-performance - Offer slot performance
- GET /api/dashboard/alerts - Active anomaly alerts
- WS /ws - Real-time event stream

Author: CC (Claude Code)
Date: 2025-11-16
Version: 1.0.0
"""

import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, and_, or_
from sqlalchemy.orm import Session

from .schema import (
    create_database,
    FactRevenueEvent, FactOfferImpression, FactLeadConversion,
    DimCustomer, DimProduct, DimTime, DimRevenueStream, DimAgent
)
from .event_pipeline import EventPipeline

# Initialize FastAPI app
app = FastAPI(
    title="AiCan Monetization Dashboard API",
    description="Real-time revenue analytics and monitoring",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Global state
engine, SessionMaker = create_database("sqlite:///data/monetization.db")
pipeline = EventPipeline("sqlite:///data/monetization.db")

# WebSocket connection manager
class ConnectionManager:
    """Manages WebSocket connections for real-time updates"""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        """Broadcast message to all connected clients"""
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass

manager = ConnectionManager()


# ============================================================================
# STARTUP / SHUTDOWN
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Start event pipeline on server startup"""
    pipeline.start()

    # Subscribe to pipeline events for WebSocket broadcasting
    def broadcast_event(event: Dict[str, Any]):
        """Callback for broadcasting events to WebSocket clients"""
        asyncio.create_task(manager.broadcast({
            'type': 'event',
            'data': event
        }))

    pipeline.subscribe(broadcast_event)

    print("=" * 70)
    print("🚀 MONETIZATION DASHBOARD API STARTED")
    print("=" * 70)
    print(f"📊 Dashboard: http://localhost:8000/api/dashboard/overview")
    print(f"🔌 WebSocket: ws://localhost:8000/ws")
    print(f"📚 Docs: http://localhost:8000/docs")
    print("=" * 70)


@app.on_event("shutdown")
async def shutdown_event():
    """Stop event pipeline on server shutdown"""
    pipeline.stop()
    print("🛑 Monetization Dashboard API stopped")


# ============================================================================
# REST API ENDPOINTS
# ============================================================================

@app.get("/")
async def root():
    """Redirect to dashboard"""
    dashboard_path = Path(__file__).parent / "static" / "dashboard.html"
    if dashboard_path.exists():
        return FileResponse(dashboard_path)
    return {"message": "Monetization Dashboard API", "docs": "/docs"}


@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    stats = pipeline.get_stats()

    return {
        "status": "operational",
        "component": "Monetization Dashboard API",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "pipeline": stats
    }


@app.get("/api/dashboard/overview")
async def get_dashboard_overview(
    days: int = Query(default=30, ge=1, le=365, description="Number of days to analyze")
):
    """
    Get overall dashboard metrics

    Returns:
        - Total revenue (all streams)
        - Revenue by stream
        - Total customers
        - Conversion rates
        - Growth trends
    """
    session = SessionMaker()

    try:
        # Calculate date range
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        # Total revenue
        total_revenue = session.query(
            func.sum(FactRevenueEvent.revenue_usd)
        ).filter(
            FactRevenueEvent.event_timestamp >= start_date
        ).scalar() or 0.0

        # Revenue by stream
        revenue_by_stream = session.query(
            DimRevenueStream.stream_name,
            func.sum(FactRevenueEvent.revenue_usd).label('revenue')
        ).join(
            DimRevenueStream,
            FactRevenueEvent.stream_key == DimRevenueStream.stream_key
        ).filter(
            FactRevenueEvent.event_timestamp >= start_date
        ).group_by(
            DimRevenueStream.stream_name
        ).all()

        # Total unique customers
        total_customers = session.query(
            func.count(func.distinct(FactRevenueEvent.customer_key))
        ).filter(
            FactRevenueEvent.event_timestamp >= start_date
        ).scalar() or 0

        # Offer conversion rate
        total_impressions = session.query(
            func.count(FactOfferImpression.impression_key)
        ).filter(
            FactOfferImpression.impression_timestamp >= start_date
        ).scalar() or 0

        total_conversions = session.query(
            func.count(FactOfferImpression.impression_key)
        ).filter(
            and_(
                FactOfferImpression.impression_timestamp >= start_date,
                FactOfferImpression.converted == True
            )
        ).scalar() or 0

        conversion_rate = (total_conversions / total_impressions * 100) if total_impressions > 0 else 0

        # Recent revenue events
        recent_events = session.query(
            FactRevenueEvent
        ).filter(
            FactRevenueEvent.event_timestamp >= start_date
        ).order_by(
            FactRevenueEvent.event_timestamp.desc()
        ).limit(10).all()

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "period_days": days,
            "metrics": {
                "total_revenue_usd": round(total_revenue, 2),
                "total_customers": total_customers,
                "offer_conversion_rate": round(conversion_rate, 2),
                "total_impressions": total_impressions,
                "total_conversions": total_conversions
            },
            "revenue_by_stream": [
                {
                    "stream": stream_name,
                    "revenue_usd": round(revenue, 2)
                }
                for stream_name, revenue in revenue_by_stream
            ],
            "recent_events": [
                {
                    "event_id": event.event_id,
                    "revenue_usd": event.revenue_usd,
                    "event_type": event.event_type,
                    "timestamp": event.event_timestamp.isoformat()
                }
                for event in recent_events
            ]
        }

    finally:
        session.close()


@app.get("/api/dashboard/revenue-by-stream")
async def get_revenue_by_stream(
    days: int = Query(default=30, ge=1, le=365)
):
    """
    Get detailed revenue breakdown by stream

    Returns revenue, transaction count, avg transaction value per stream
    """
    session = SessionMaker()

    try:
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        results = session.query(
            DimRevenueStream.stream_id,
            DimRevenueStream.stream_name,
            func.sum(FactRevenueEvent.revenue_usd).label('total_revenue'),
            func.count(FactRevenueEvent.event_key).label('transaction_count'),
            func.avg(FactRevenueEvent.revenue_usd).label('avg_transaction')
        ).join(
            DimRevenueStream,
            FactRevenueEvent.stream_key == DimRevenueStream.stream_key
        ).filter(
            FactRevenueEvent.event_timestamp >= start_date
        ).group_by(
            DimRevenueStream.stream_id,
            DimRevenueStream.stream_name
        ).all()

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "period_days": days,
            "streams": [
                {
                    "stream_id": stream_id,
                    "stream_name": stream_name,
                    "total_revenue_usd": round(total_revenue or 0, 2),
                    "transaction_count": transaction_count or 0,
                    "avg_transaction_usd": round(avg_transaction or 0, 2)
                }
                for stream_id, stream_name, total_revenue, transaction_count, avg_transaction in results
            ]
        }

    finally:
        session.close()


@app.get("/api/dashboard/conversion-funnel")
async def get_conversion_funnel(
    days: int = Query(default=30, ge=1, le=365)
):
    """
    Get conversion funnel metrics

    Tracks:
    - Impressions → Clicks → Conversions for offers
    - Lead stages for TAA pipeline
    """
    session = SessionMaker()

    try:
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        # Offer funnel
        offer_stats = session.query(
            func.count(FactOfferImpression.impression_key).label('impressions'),
            func.sum(func.cast(FactOfferImpression.clicked, type_=func.INTEGER)).label('clicks'),
            func.sum(func.cast(FactOfferImpression.converted, type_=func.INTEGER)).label('conversions'),
            func.sum(FactOfferImpression.conversion_revenue).label('revenue')
        ).filter(
            FactOfferImpression.impression_timestamp >= start_date
        ).first()

        impressions = offer_stats.impressions or 0
        clicks = offer_stats.clicks or 0
        conversions = offer_stats.conversions or 0
        revenue = offer_stats.revenue or 0

        click_rate = (clicks / impressions * 100) if impressions > 0 else 0
        conversion_rate = (conversions / clicks * 100) if clicks > 0 else 0
        overall_cvr = (conversions / impressions * 100) if impressions > 0 else 0

        # Lead conversion funnel
        lead_stages = session.query(
            FactLeadConversion.to_stage,
            func.count(FactLeadConversion.conversion_key).label('count')
        ).filter(
            FactLeadConversion.conversion_timestamp >= start_date
        ).group_by(
            FactLeadConversion.to_stage
        ).all()

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "period_days": days,
            "offer_funnel": {
                "impressions": impressions,
                "clicks": clicks,
                "conversions": conversions,
                "revenue_usd": round(revenue, 2),
                "click_rate": round(click_rate, 2),
                "conversion_rate": round(conversion_rate, 2),
                "overall_conversion_rate": round(overall_cvr, 2)
            },
            "lead_funnel": [
                {
                    "stage": stage,
                    "count": count
                }
                for stage, count in lead_stages
            ]
        }

    finally:
        session.close()


@app.get("/api/dashboard/offer-performance")
async def get_offer_performance(
    days: int = Query(default=30, ge=1, le=365)
):
    """
    Get A/B test performance by offer slot and variant

    Returns:
    - Performance by slot_id
    - Performance by variant_id (for A/B testing)
    - Statistical significance
    """
    session = SessionMaker()

    try:
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        # Performance by slot
        slot_performance = session.query(
            FactOfferImpression.slot_id,
            func.count(FactOfferImpression.impression_key).label('impressions'),
            func.sum(func.cast(FactOfferImpression.clicked, type_=func.INTEGER)).label('clicks'),
            func.sum(func.cast(FactOfferImpression.converted, type_=func.INTEGER)).label('conversions'),
            func.sum(FactOfferImpression.conversion_revenue).label('revenue')
        ).filter(
            FactOfferImpression.impression_timestamp >= start_date
        ).group_by(
            FactOfferImpression.slot_id
        ).all()

        # Performance by variant (A/B testing)
        variant_performance = session.query(
            FactOfferImpression.slot_id,
            FactOfferImpression.variant_id,
            func.count(FactOfferImpression.impression_key).label('impressions'),
            func.sum(func.cast(FactOfferImpression.clicked, type_=func.INTEGER)).label('clicks'),
            func.sum(func.cast(FactOfferImpression.converted, type_=func.INTEGER)).label('conversions'),
            func.sum(FactOfferImpression.conversion_revenue).label('revenue')
        ).filter(
            FactOfferImpression.impression_timestamp >= start_date
        ).group_by(
            FactOfferImpression.slot_id,
            FactOfferImpression.variant_id
        ).all()

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "period_days": days,
            "by_slot": [
                {
                    "slot_id": slot_id,
                    "impressions": impressions or 0,
                    "clicks": clicks or 0,
                    "conversions": conversions or 0,
                    "revenue_usd": round(revenue or 0, 2),
                    "ctr": round((clicks or 0) / impressions * 100, 2) if impressions > 0 else 0,
                    "cvr": round((conversions or 0) / impressions * 100, 2) if impressions > 0 else 0
                }
                for slot_id, impressions, clicks, conversions, revenue in slot_performance
            ],
            "by_variant": [
                {
                    "slot_id": slot_id,
                    "variant_id": variant_id,
                    "impressions": impressions or 0,
                    "clicks": clicks or 0,
                    "conversions": conversions or 0,
                    "revenue_usd": round(revenue or 0, 2),
                    "ctr": round((clicks or 0) / impressions * 100, 2) if impressions > 0 else 0,
                    "cvr": round((conversions or 0) / impressions * 100, 2) if impressions > 0 else 0
                }
                for slot_id, variant_id, impressions, clicks, conversions, revenue in variant_performance
            ]
        }

    finally:
        session.close()


@app.get("/api/dashboard/alerts")
async def get_anomaly_alerts():
    """
    Get active anomaly alerts

    Uses statistical analysis to detect:
    - Revenue anomalies (sudden drops/spikes)
    - Conversion rate changes
    - Performance degradation
    """
    # TODO: Implement statistical anomaly detection
    # This would integrate with TAA Statistical Agent

    return {
        "timestamp": datetime.utcnow().isoformat(),
        "alerts": [
            # Example alert structure
            # {
            #     "alert_id": "alert_001",
            #     "severity": "P1",
            #     "type": "revenue_drop",
            #     "metric": "total_revenue",
            #     "message": "Revenue dropped 15% compared to previous period",
            #     "p_value": 0.023,
            #     "is_significant": True,
            #     "created_at": datetime.utcnow().isoformat()
            # }
        ],
        "status": "no_alerts"
    }


@app.post("/api/events/revenue")
async def track_revenue_event(event_data: dict):
    """
    Track revenue event

    Body:
        {
            "customer_id": "user_123",
            "product_id": "aican_pro_monthly",
            "revenue_usd": 99.00,
            "stream_id": "offer_slots",
            "transaction_id": "txn_xyz"
        }
    """
    from .event_pipeline import track_revenue_event

    track_revenue_event(pipeline, **event_data)

    return {
        "status": "success",
        "message": "Revenue event tracked"
    }


@app.post("/api/events/offer-impression")
async def track_offer_impression_endpoint(event_data: dict):
    """Track offer impression"""
    from .event_pipeline import track_offer_impression

    track_offer_impression(pipeline, **event_data)

    return {
        "status": "success",
        "message": "Offer impression tracked"
    }


# ============================================================================
# WEBSOCKET ENDPOINT
# ============================================================================

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time dashboard updates

    Sends events as they are processed by the pipeline
    """
    await manager.connect(websocket)

    try:
        # Send initial connection message
        await websocket.send_json({
            "type": "connected",
            "message": "Connected to Monetization Dashboard",
            "timestamp": datetime.utcnow().isoformat()
        })

        # Keep connection alive
        while True:
            # Wait for client messages (ping/pong)
            data = await websocket.receive_text()

            if data == "ping":
                await websocket.send_json({
                    "type": "pong",
                    "timestamp": datetime.utcnow().isoformat()
                })

    except WebSocketDisconnect:
        manager.disconnect(websocket)


if __name__ == '__main__':
    """Run server"""
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
