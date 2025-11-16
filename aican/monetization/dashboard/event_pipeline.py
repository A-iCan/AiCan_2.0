#!/usr/bin/env python3
"""
Real-Time Event Streaming Pipeline for Monetization Dashboard

Architecture (inspired by Google Analytics 4):
1. Event Collection → In-memory queue (simulates Pub/Sub)
2. Event Processing → Transform to schema format
3. Data Persistence → Write to database
4. Real-Time Broadcasting → WebSocket notifications

Event Sources:
- Offer API Server (impressions, clicks, conversions)
- Monetization Agent (Gumroad sales, lead captures)
- TAA Agent (lead → opportunity transitions)

Author: CC (Claude Code)
Date: 2025-11-16
Version: 1.0.0
"""

import asyncio
import json
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional, Callable
from queue import Queue
from threading import Thread
import logging

from .schema import (
    create_database, initialize_dimensions,
    FactRevenueEvent, FactOfferImpression, FactLeadConversion,
    DimCustomer, DimProduct, DimTime, DimRevenueStream, DimAgent
)

logger = logging.getLogger(__name__)


class EventPipeline:
    """
    Real-time event streaming pipeline

    Inspired by:
    - Google Cloud Pub/Sub + Dataflow architecture
    - Mixpanel event ingestion API
    - Amplitude batch event API
    """

    def __init__(self, database_url: str = "sqlite:///data/monetization.db"):
        """
        Initialize event pipeline

        Args:
            database_url: SQLAlchemy database URL
        """
        # Create database connection
        self.engine, self.SessionMaker = create_database(database_url)

        # Initialize dimensions
        session = self.SessionMaker()
        initialize_dimensions(session)
        session.close()

        # Event queue (simulates Pub/Sub)
        self.event_queue: Queue = Queue(maxsize=10000)

        # Processing state
        self.is_running = False
        self.processed_count = 0
        self.error_count = 0

        # WebSocket subscribers (for real-time updates)
        self.subscribers: List[Callable] = []

        # Start background processor
        self.processor_thread: Optional[Thread] = None

        logger.info("Event pipeline initialized")

    def start(self):
        """Start background event processor"""
        if self.is_running:
            logger.warning("Pipeline already running")
            return

        self.is_running = True
        self.processor_thread = Thread(target=self._process_events, daemon=True)
        self.processor_thread.start()

        logger.info("Event pipeline started")

    def stop(self):
        """Stop background event processor"""
        self.is_running = False
        if self.processor_thread:
            self.processor_thread.join(timeout=5)

        logger.info(f"Event pipeline stopped (processed: {self.processed_count}, errors: {self.error_count})")

    def subscribe(self, callback: Callable):
        """
        Subscribe to real-time events

        Args:
            callback: Function to call with event data
        """
        self.subscribers.append(callback)

    def ingest_event(self, event: Dict[str, Any]):
        """
        Ingest event into pipeline

        Args:
            event: Event dictionary with 'event_type' and 'properties'

        Example:
            pipeline.ingest_event({
                'event_type': 'revenue_event',
                'properties': {
                    'customer_id': 'user_123',
                    'product_id': 'aican_pro_monthly',
                    'revenue_usd': 99.00,
                    'transaction_id': 'txn_xyz',
                    'stream_id': 'offer_slots'
                }
            })
        """
        try:
            # Add timestamp if not present
            if 'timestamp' not in event:
                event['timestamp'] = datetime.utcnow().isoformat()

            # Add event ID if not present
            if 'event_id' not in event.get('properties', {}):
                if 'properties' not in event:
                    event['properties'] = {}
                event['properties']['event_id'] = str(uuid.uuid4())

            self.event_queue.put(event, timeout=1)

        except Exception as e:
            logger.error(f"Failed to ingest event: {e}")
            self.error_count += 1

    def _process_events(self):
        """Background event processor (runs in separate thread)"""
        logger.info("Event processor started")

        while self.is_running:
            try:
                # Get event from queue (with timeout to allow shutdown)
                event = self.event_queue.get(timeout=1)

                # Process event
                self._process_single_event(event)

                # Notify subscribers
                self._notify_subscribers(event)

                self.processed_count += 1

            except Exception as e:
                if self.is_running:  # Only log if not shutting down
                    logger.error(f"Event processing error: {e}")
                    self.error_count += 1

        logger.info("Event processor stopped")

    def _process_single_event(self, event: Dict[str, Any]):
        """
        Process single event and write to database

        Args:
            event: Event dictionary
        """
        event_type = event.get('event_type')
        properties = event.get('properties', {})

        session = self.SessionMaker()

        try:
            if event_type == 'revenue_event':
                self._process_revenue_event(session, properties)
            elif event_type == 'offer_impression':
                self._process_offer_impression(session, properties)
            elif event_type == 'offer_click':
                self._process_offer_click(session, properties)
            elif event_type == 'offer_conversion':
                self._process_offer_conversion(session, properties)
            elif event_type == 'lead_conversion':
                self._process_lead_conversion(session, properties)
            else:
                logger.warning(f"Unknown event type: {event_type}")

            session.commit()

        except Exception as e:
            session.rollback()
            logger.error(f"Database write error for {event_type}: {e}")
            raise

        finally:
            session.close()

    def _process_revenue_event(self, session, properties: Dict[str, Any]):
        """Process revenue event"""
        # Get or create customer
        customer = self._get_or_create_customer(
            session,
            customer_id=properties['customer_id'],
            email=properties.get('email'),
            name=properties.get('customer_name')
        )

        # Get product
        product = session.query(DimProduct).filter_by(
            product_id=properties['product_id']
        ).first()

        if not product:
            logger.warning(f"Product not found: {properties['product_id']}")
            return

        # Get time dimension
        event_time = datetime.fromisoformat(properties.get('timestamp', datetime.utcnow().isoformat()))
        time_record = self._get_time_dimension(session, event_time)

        # Get revenue stream
        stream = session.query(DimRevenueStream).filter_by(
            stream_id=properties['stream_id']
        ).first()

        # Get agent (optional)
        agent = None
        if 'agent_id' in properties:
            agent = session.query(DimAgent).filter_by(
                agent_id=properties['agent_id']
            ).first()

        # Create revenue event
        revenue_event = FactRevenueEvent(
            event_id=properties.get('event_id', str(uuid.uuid4())),
            customer_key=customer.customer_key,
            product_key=product.product_key,
            time_key=time_record.time_key,
            stream_key=stream.stream_key,
            agent_key=agent.agent_key if agent else None,
            revenue_usd=properties['revenue_usd'],
            quantity=properties.get('quantity', 1),
            event_type=properties.get('event_type', 'sale'),
            payment_method=properties.get('payment_method'),
            transaction_id=properties.get('transaction_id'),
            event_timestamp=event_time,
            properties=properties
        )

        session.add(revenue_event)
        logger.info(f"Revenue event recorded: ${properties['revenue_usd']} from {properties['customer_id']}")

    def _process_offer_impression(self, session, properties: Dict[str, Any]):
        """Process offer impression event"""
        # Get or create customer
        customer = self._get_or_create_customer(
            session,
            customer_id=properties['customer_id'],
            email=properties.get('email')
        )

        # Get time dimension
        event_time = datetime.fromisoformat(properties.get('timestamp', datetime.utcnow().isoformat()))
        time_record = self._get_time_dimension(session, event_time)

        # Get revenue stream (offer_slots)
        stream = session.query(DimRevenueStream).filter_by(
            stream_id='offer_slots'
        ).first()

        # Create impression record
        impression = FactOfferImpression(
            impression_id=properties.get('impression_id', str(uuid.uuid4())),
            customer_key=customer.customer_key,
            time_key=time_record.time_key,
            stream_key=stream.stream_key,
            slot_id=properties['slot_id'],
            variant_id=properties['variant_id'],
            offer_id=properties['offer_id'],
            shown=True,
            clicked=False,
            dismissed=False,
            converted=False,
            impression_timestamp=event_time,
            properties=properties
        )

        session.add(impression)
        logger.info(f"Offer impression: {properties['slot_id']} to {properties['customer_id']}")

    def _process_offer_click(self, session, properties: Dict[str, Any]):
        """Process offer click event - update existing impression"""
        impression = session.query(FactOfferImpression).filter_by(
            slot_id=properties['slot_id'],
            customer_key=session.query(DimCustomer).filter_by(
                customer_id=properties['customer_id'],
                is_current=True
            ).first().customer_key
        ).order_by(FactOfferImpression.impression_timestamp.desc()).first()

        if impression:
            impression.clicked = True
            impression.click_timestamp = datetime.utcnow()
            logger.info(f"Offer clicked: {properties['slot_id']} by {properties['customer_id']}")

    def _process_offer_conversion(self, session, properties: Dict[str, Any]):
        """Process offer conversion event - update existing impression"""
        impression = session.query(FactOfferImpression).filter_by(
            slot_id=properties['slot_id'],
            customer_key=session.query(DimCustomer).filter_by(
                customer_id=properties['customer_id'],
                is_current=True
            ).first().customer_key
        ).order_by(FactOfferImpression.impression_timestamp.desc()).first()

        if impression:
            impression.converted = True
            impression.conversion_revenue = properties.get('revenue', 0)
            impression.conversion_timestamp = datetime.utcnow()
            impression.time_to_conversion_seconds = int(
                (impression.conversion_timestamp - impression.impression_timestamp).total_seconds()
            )
            logger.info(f"Offer converted: {properties['slot_id']} - ${properties.get('revenue', 0)}")

    def _process_lead_conversion(self, session, properties: Dict[str, Any]):
        """Process lead conversion event"""
        # Get or create customer
        customer = self._get_or_create_customer(
            session,
            customer_id=properties['customer_id'],
            email=properties.get('email')
        )

        # Get time dimension
        event_time = datetime.fromisoformat(properties.get('timestamp', datetime.utcnow().isoformat()))
        time_record = self._get_time_dimension(session, event_time)

        # Get revenue stream (TAA)
        stream = session.query(DimRevenueStream).filter_by(
            stream_id='taa_service'
        ).first()

        # Create lead conversion record
        conversion = FactLeadConversion(
            conversion_id=properties.get('conversion_id', str(uuid.uuid4())),
            customer_key=customer.customer_key,
            time_key=time_record.time_key,
            stream_key=stream.stream_key,
            lead_id=properties['lead_id'],
            opportunity_id=properties.get('opportunity_id'),
            from_stage=properties['from_stage'],
            to_stage=properties['to_stage'],
            stage_duration_seconds=properties.get('stage_duration_seconds'),
            probability=properties.get('probability', 0),
            expected_revenue=properties.get('expected_revenue', 0),
            actual_revenue=properties.get('actual_revenue'),
            conversion_timestamp=event_time,
            properties=properties
        )

        session.add(conversion)
        logger.info(f"Lead conversion: {properties['from_stage']} → {properties['to_stage']}")

    def _get_or_create_customer(
        self,
        session,
        customer_id: str,
        email: Optional[str] = None,
        name: Optional[str] = None
    ) -> DimCustomer:
        """Get or create customer dimension record (SCD Type 2)"""
        # Check for current customer record
        customer = session.query(DimCustomer).filter_by(
            customer_id=customer_id,
            is_current=True
        ).first()

        if not customer:
            # Create new customer
            customer = DimCustomer(
                customer_id=customer_id,
                email=email,
                name=name,
                plan='free',
                is_current=True
            )
            session.add(customer)
            session.flush()  # Get customer_key

        return customer

    def _get_time_dimension(self, session, dt: datetime) -> DimTime:
        """Get time dimension record for date"""
        date_only = dt.replace(hour=0, minute=0, second=0, microsecond=0)

        time_record = session.query(DimTime).filter_by(date=date_only).first()

        if not time_record:
            # Create time record on-the-fly
            time_record = DimTime(
                date=date_only,
                year=date_only.year,
                quarter=(date_only.month - 1) // 3 + 1,
                month=date_only.month,
                month_name=date_only.strftime('%B'),
                week=date_only.isocalendar()[1],
                day=date_only.day,
                day_of_week=date_only.weekday(),
                day_of_week_name=date_only.strftime('%A'),
                is_weekend=date_only.weekday() >= 5,
                fiscal_year=date_only.year,
                fiscal_quarter=(date_only.month - 1) // 3 + 1,
            )
            session.add(time_record)
            session.flush()

        return time_record

    def _notify_subscribers(self, event: Dict[str, Any]):
        """Notify all WebSocket subscribers of new event"""
        for callback in self.subscribers:
            try:
                callback(event)
            except Exception as e:
                logger.error(f"Subscriber notification error: {e}")

    def get_stats(self) -> Dict[str, Any]:
        """Get pipeline statistics"""
        return {
            'is_running': self.is_running,
            'processed_count': self.processed_count,
            'error_count': self.error_count,
            'queue_size': self.event_queue.qsize(),
            'subscriber_count': len(self.subscribers)
        }


# ============================================================================
# EVENT INGESTION HELPERS
# ============================================================================

def track_revenue_event(
    pipeline: EventPipeline,
    customer_id: str,
    product_id: str,
    revenue_usd: float,
    stream_id: str,
    transaction_id: Optional[str] = None,
    **kwargs
):
    """
    Helper to track revenue event

    Args:
        pipeline: EventPipeline instance
        customer_id: Customer ID
        product_id: Product ID
        revenue_usd: Revenue in USD
        stream_id: Revenue stream ID
        transaction_id: Transaction ID (optional)
        **kwargs: Additional properties
    """
    pipeline.ingest_event({
        'event_type': 'revenue_event',
        'properties': {
            'customer_id': customer_id,
            'product_id': product_id,
            'revenue_usd': revenue_usd,
            'stream_id': stream_id,
            'transaction_id': transaction_id,
            **kwargs
        }
    })


def track_offer_impression(
    pipeline: EventPipeline,
    customer_id: str,
    slot_id: str,
    variant_id: str,
    offer_id: str,
    **kwargs
):
    """Helper to track offer impression"""
    pipeline.ingest_event({
        'event_type': 'offer_impression',
        'properties': {
            'customer_id': customer_id,
            'slot_id': slot_id,
            'variant_id': variant_id,
            'offer_id': offer_id,
            **kwargs
        }
    })


def track_offer_click(
    pipeline: EventPipeline,
    customer_id: str,
    slot_id: str,
    **kwargs
):
    """Helper to track offer click"""
    pipeline.ingest_event({
        'event_type': 'offer_click',
        'properties': {
            'customer_id': customer_id,
            'slot_id': slot_id,
            **kwargs
        }
    })


def track_offer_conversion(
    pipeline: EventPipeline,
    customer_id: str,
    slot_id: str,
    revenue: float,
    **kwargs
):
    """Helper to track offer conversion"""
    pipeline.ingest_event({
        'event_type': 'offer_conversion',
        'properties': {
            'customer_id': customer_id,
            'slot_id': slot_id,
            'revenue': revenue,
            **kwargs
        }
    })


if __name__ == '__main__':
    """Test event pipeline"""
    import time

    print("=" * 70)
    print("EVENT PIPELINE TEST")
    print("=" * 70)

    # Create pipeline
    pipeline = EventPipeline()
    pipeline.start()

    # Test revenue events
    print("\n📊 Generating test events...")

    track_revenue_event(
        pipeline,
        customer_id='test_user_001',
        product_id='aican_pro_monthly',
        revenue_usd=99.00,
        stream_id='offer_slots',
        transaction_id='txn_test_001'
    )

    track_offer_impression(
        pipeline,
        customer_id='test_user_002',
        slot_id='automation_run_success',
        variant_id='control',
        offer_id='upgrade_to_pro'
    )

    # Wait for processing
    time.sleep(2)

    # Get stats
    stats = pipeline.get_stats()
    print(f"\n📈 Pipeline Stats:")
    print(f"   Processed: {stats['processed_count']}")
    print(f"   Errors: {stats['error_count']}")
    print(f"   Queue size: {stats['queue_size']}")

    # Stop pipeline
    pipeline.stop()

    print("\n" + "=" * 70)
    print("✅ EVENT PIPELINE TEST COMPLETE")
    print("=" * 70)
