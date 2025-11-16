#!/usr/bin/env python3
"""
Monetization Dashboard Data Schema (STAR Schema)

Based on industry best practices from:
- Google Analytics 4 event-based architecture
- Mixpanel/Amplitude behavioral analytics
- Kimball dimensional modeling methodology

Architecture:
- Fact tables: revenue_events, offer_impressions, lead_conversions
- Dimension tables: customer, product, time, revenue_stream, agent

Author: CC (Claude Code)
Date: 2025-11-16
Version: 1.0.0
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, ForeignKey,
    Boolean, JSON, create_engine, Index
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker

Base = declarative_base()


# ============================================================================
# DIMENSION TABLES
# ============================================================================

class DimCustomer(Base):
    """
    Customer dimension - Slowly Changing Dimension Type 2

    Tracks customer attributes over time
    """
    __tablename__ = 'dim_customer'

    customer_key = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(String(255), nullable=False, index=True)  # Business key
    email = Column(String(255), index=True)
    name = Column(String(255))
    plan = Column(String(50))  # free, pro, enterprise
    signup_date = Column(DateTime)
    country = Column(String(100))

    # SCD Type 2 fields
    effective_date = Column(DateTime, default=datetime.utcnow)
    end_date = Column(DateTime)  # NULL for current record
    is_current = Column(Boolean, default=True, index=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        Index('idx_customer_current', 'customer_id', 'is_current'),
    )


class DimProduct(Base):
    """
    Product dimension

    SKUs, pricing tiers, features
    """
    __tablename__ = 'dim_product'

    product_key = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(String(255), unique=True, nullable=False, index=True)
    product_name = Column(String(255), nullable=False)
    product_category = Column(String(100))  # subscription, one-time, add-on
    price = Column(Float)
    currency = Column(String(3), default='USD')
    billing_cycle = Column(String(50))  # monthly, annual, one-time

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DimTime(Base):
    """
    Time dimension - Pre-populated date lookup table

    Enables period-over-period analysis, seasonality detection
    """
    __tablename__ = 'dim_time'

    time_key = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(DateTime, unique=True, nullable=False, index=True)

    # Date attributes
    year = Column(Integer, index=True)
    quarter = Column(Integer)
    month = Column(Integer, index=True)
    month_name = Column(String(20))
    week = Column(Integer)
    day = Column(Integer)
    day_of_week = Column(Integer)
    day_of_week_name = Column(String(20))

    # Business calendar
    is_weekend = Column(Boolean)
    is_holiday = Column(Boolean, default=False)
    fiscal_year = Column(Integer)
    fiscal_quarter = Column(Integer)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)


class DimRevenueStream(Base):
    """
    Revenue stream dimension

    Categorizes revenue sources (TAA, DevAge, OfferSlot, etc.)
    """
    __tablename__ = 'dim_revenue_stream'

    stream_key = Column(Integer, primary_key=True, autoincrement=True)
    stream_id = Column(String(100), unique=True, nullable=False, index=True)
    stream_name = Column(String(255), nullable=False)
    stream_category = Column(String(100))  # service, marketplace, monetization_surface
    description = Column(String(500))

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class DimAgent(Base):
    """
    Agent dimension

    Tracks agents that generate revenue (TAA, DevAge agents, etc.)
    """
    __tablename__ = 'dim_agent'

    agent_key = Column(Integer, primary_key=True, autoincrement=True)
    agent_id = Column(String(255), unique=True, nullable=False, index=True)
    agent_name = Column(String(255), nullable=False)
    agent_type = Column(String(100))  # taa, devage, monetization, etc.
    agent_version = Column(String(50))

    # Performance tracking
    success_rate = Column(Float)
    avg_latency_ms = Column(Float)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# ============================================================================
# FACT TABLES
# ============================================================================

class FactRevenueEvent(Base):
    """
    Revenue event fact table

    Atomic grain: One row per revenue-generating event

    Captures:
    - Gumroad sales
    - Stripe payments
    - Trial conversions
    - Marketplace transactions
    """
    __tablename__ = 'fact_revenue_event'

    event_key = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(255), unique=True, nullable=False, index=True)

    # Foreign keys to dimensions
    customer_key = Column(Integer, ForeignKey('dim_customer.customer_key'), index=True)
    product_key = Column(Integer, ForeignKey('dim_product.product_key'), index=True)
    time_key = Column(Integer, ForeignKey('dim_time.time_key'), index=True)
    stream_key = Column(Integer, ForeignKey('dim_revenue_stream.stream_key'), index=True)
    agent_key = Column(Integer, ForeignKey('dim_agent.agent_key'), index=True, nullable=True)

    # Measures (metrics)
    revenue_usd = Column(Float, nullable=False)
    quantity = Column(Integer, default=1)

    # Degenerate dimensions (attributes without separate dimension table)
    event_type = Column(String(100), index=True)  # sale, refund, trial_conversion
    payment_method = Column(String(50))
    transaction_id = Column(String(255), index=True)

    # Event metadata
    event_timestamp = Column(DateTime, nullable=False, index=True)
    properties = Column(JSON)  # Additional event properties

    # Relationships
    customer = relationship('DimCustomer')
    product = relationship('DimProduct')
    time = relationship('DimTime')
    stream = relationship('DimRevenueStream')
    agent = relationship('DimAgent')

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index('idx_revenue_time_stream', 'time_key', 'stream_key'),
        Index('idx_revenue_customer_time', 'customer_key', 'time_key'),
    )


class FactOfferImpression(Base):
    """
    Offer impression fact table

    Atomic grain: One row per offer impression/interaction

    Tracks:
    - Impressions (offer shown)
    - Clicks (user clicked CTA)
    - Dismissals (user closed offer)
    - Conversions (user completed purchase)
    """
    __tablename__ = 'fact_offer_impression'

    impression_key = Column(Integer, primary_key=True, autoincrement=True)
    impression_id = Column(String(255), unique=True, nullable=False, index=True)

    # Foreign keys
    customer_key = Column(Integer, ForeignKey('dim_customer.customer_key'), index=True)
    product_key = Column(Integer, ForeignKey('dim_product.product_key'), index=True, nullable=True)
    time_key = Column(Integer, ForeignKey('dim_time.time_key'), index=True)
    stream_key = Column(Integer, ForeignKey('dim_revenue_stream.stream_key'), index=True)

    # Offer details
    slot_id = Column(String(255), index=True)
    variant_id = Column(String(255), index=True)
    offer_id = Column(String(255), index=True)

    # Interaction metrics
    shown = Column(Boolean, default=False)
    clicked = Column(Boolean, default=False)
    dismissed = Column(Boolean, default=False)
    converted = Column(Boolean, default=False)

    # Conversion metrics
    conversion_revenue = Column(Float)
    conversion_timestamp = Column(DateTime)
    time_to_conversion_seconds = Column(Integer)  # seconds from impression to conversion

    # Event timestamps
    impression_timestamp = Column(DateTime, nullable=False, index=True)
    click_timestamp = Column(DateTime)
    dismiss_timestamp = Column(DateTime)

    # Metadata
    properties = Column(JSON)

    # Relationships
    customer = relationship('DimCustomer')
    product = relationship('DimProduct')
    time = relationship('DimTime')
    stream = relationship('DimRevenueStream')

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index('idx_offer_slot_variant', 'slot_id', 'variant_id'),
        Index('idx_offer_conversion', 'converted', 'time_key'),
    )


class FactLeadConversion(Base):
    """
    Lead conversion fact table

    Atomic grain: One row per lead conversion stage transition

    Tracks:
    - Lead capture → Qualified
    - Qualified → Demo scheduled
    - Demo → Proposal sent
    - Proposal → Closed won/lost
    """
    __tablename__ = 'fact_lead_conversion'

    conversion_key = Column(Integer, primary_key=True, autoincrement=True)
    conversion_id = Column(String(255), unique=True, nullable=False, index=True)

    # Foreign keys
    customer_key = Column(Integer, ForeignKey('dim_customer.customer_key'), index=True)
    product_key = Column(Integer, ForeignKey('dim_product.product_key'), index=True, nullable=True)
    time_key = Column(Integer, ForeignKey('dim_time.time_key'), index=True)
    stream_key = Column(Integer, ForeignKey('dim_revenue_stream.stream_key'), index=True)
    agent_key = Column(Integer, ForeignKey('dim_agent.agent_key'), index=True, nullable=True)

    # Lead details
    lead_id = Column(String(255), index=True)
    opportunity_id = Column(String(255), index=True)

    # Conversion funnel
    from_stage = Column(String(100), index=True)
    to_stage = Column(String(100), index=True)

    # Metrics
    stage_duration_seconds = Column(Integer)  # Time spent in previous stage
    probability = Column(Float)  # Conversion probability (0-1)
    expected_revenue = Column(Float)  # Probability * deal value
    actual_revenue = Column(Float, nullable=True)  # Only for closed won

    # Timestamps
    conversion_timestamp = Column(DateTime, nullable=False, index=True)

    # Metadata
    properties = Column(JSON)

    # Relationships
    customer = relationship('DimCustomer')
    product = relationship('DimProduct')
    time = relationship('DimTime')
    stream = relationship('DimRevenueStream')
    agent = relationship('DimAgent')

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index('idx_lead_stage', 'from_stage', 'to_stage'),
        Index('idx_lead_time', 'time_key', 'to_stage'),
    )


# ============================================================================
# DATABASE UTILITIES
# ============================================================================

def create_database(database_url: str = "sqlite:///data/monetization.db"):
    """
    Create database and all tables

    Args:
        database_url: SQLAlchemy database URL

    Returns:
        engine, session_maker
    """
    engine = create_engine(database_url, echo=False)
    Base.metadata.create_all(engine)

    SessionMaker = sessionmaker(bind=engine)

    return engine, SessionMaker


def initialize_dimensions(session):
    """
    Pre-populate dimension tables with initial data

    Args:
        session: SQLAlchemy session
    """
    # Create revenue streams
    streams = [
        DimRevenueStream(
            stream_id='taa_service',
            stream_name='TAA Service Revenue',
            stream_category='service',
            description='Revenue from TAA code review and analysis service'
        ),
        DimRevenueStream(
            stream_id='devage_marketplace',
            stream_name='DevAge Agent Marketplace',
            stream_category='marketplace',
            description='Revenue from DevAge agent marketplace transactions'
        ),
        DimRevenueStream(
            stream_id='offer_slots',
            stream_name='Offer Slot Monetization',
            stream_category='monetization_surface',
            description='Revenue from contextual offers and upsells'
        ),
    ]

    for stream in streams:
        existing = session.query(DimRevenueStream).filter_by(stream_id=stream.stream_id).first()
        if not existing:
            session.add(stream)

    # Create products
    products = [
        DimProduct(
            product_id='aican_pro_monthly',
            product_name='AiCan Pro Monthly',
            product_category='subscription',
            price=99.00,
            currency='USD',
            billing_cycle='monthly'
        ),
        DimProduct(
            product_id='aican_pro_annual',
            product_name='AiCan Pro Annual',
            product_category='subscription',
            price=990.00,
            currency='USD',
            billing_cycle='annual'
        ),
        DimProduct(
            product_id='taa_code_review',
            product_name='TAA Code Review',
            product_category='one-time',
            price=199.00,
            currency='USD',
            billing_cycle='one-time'
        ),
    ]

    for product in products:
        existing = session.query(DimProduct).filter_by(product_id=product.product_id).first()
        if not existing:
            session.add(product)

    # Populate time dimension for current year
    from datetime import date, timedelta

    start_date = date(2025, 1, 1)
    end_date = date(2025, 12, 31)

    current_date = start_date
    while current_date <= end_date:
        dt = datetime.combine(current_date, datetime.min.time())

        existing = session.query(DimTime).filter_by(date=dt).first()
        if not existing:
            time_record = DimTime(
                date=dt,
                year=current_date.year,
                quarter=(current_date.month - 1) // 3 + 1,
                month=current_date.month,
                month_name=current_date.strftime('%B'),
                week=current_date.isocalendar()[1],
                day=current_date.day,
                day_of_week=current_date.weekday(),
                day_of_week_name=current_date.strftime('%A'),
                is_weekend=current_date.weekday() >= 5,
                fiscal_year=current_date.year,
                fiscal_quarter=(current_date.month - 1) // 3 + 1,
            )
            session.add(time_record)

        current_date += timedelta(days=1)

    session.commit()


if __name__ == '__main__':
    """Test schema creation"""
    print("=" * 70)
    print("MONETIZATION DASHBOARD SCHEMA")
    print("=" * 70)

    # Create database
    engine, SessionMaker = create_database("sqlite:///data/monetization.db")
    print(f"✅ Database created: data/monetization.db")

    # Initialize dimensions
    session = SessionMaker()
    initialize_dimensions(session)
    session.close()

    print(f"✅ Dimension tables populated")

    # Print schema summary
    print(f"\nDimension Tables:")
    print(f"  - dim_customer: Customer attributes (SCD Type 2)")
    print(f"  - dim_product: Product/SKU catalog")
    print(f"  - dim_time: Date/time lookup (365 rows for 2025)")
    print(f"  - dim_revenue_stream: Revenue stream categorization")
    print(f"  - dim_agent: Agent information")

    print(f"\nFact Tables:")
    print(f"  - fact_revenue_event: Revenue-generating events")
    print(f"  - fact_offer_impression: Offer slot impressions/conversions")
    print(f"  - fact_lead_conversion: Lead funnel transitions")

    print("=" * 70)
    print("SCHEMA READY FOR ANALYTICS")
    print("=" * 70)
