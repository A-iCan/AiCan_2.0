# Team Beta: PostgreSQL Backend & Analytics Infrastructure (Track T1)

**Authority:** GG (Lead Strategist)
**Team:** Beta (200 CC sessions)
**Track:** T1 (Offer Slots Framework)
**Phase:** X (Execution - ADSM)
**Timestamp:** 2025-11-15
**Correlation ID:** team-beta-postgresql-analytics-v1

---

## Executive Summary

PostgreSQL backend infrastructure implementation for persistent tracking of Offer Slots analytics and metrics. Supports real-time metrics collection, analytics aggregation, and integration with Mixpanel/PostHog.

**Infrastructure Components:**
- PostgreSQL database schema
- Analytics bridge (Mixpanel/PostHog integration)
- Real-time metrics pipeline
- Dashboard aggregations

**Team Allocation:** 200 CC sessions
**Duration:** Phase X (Execution) - 6-8 hours
**Success Metric:** All tables created, integration tests passing

---

## Database Schema Design

### Tables Overview

```
├── offer_impressions (core tracking)
├── offer_conversions (revenue tracking)
├── offer_dismissals (user behavior)
├── analytics_events (event stream)
├── user_sessions (session context)
└── metrics_aggregations (hourly/daily rolls)
```

---

### 1. Offer Impressions Table

Tracks every time an offer is shown to a user.

```sql
CREATE TABLE offer_impressions (
    id BIGSERIAL PRIMARY KEY,
    slot_id VARCHAR(255) NOT NULL,
    variant_id VARCHAR(255) NOT NULL,
    user_id VARCHAR(255) NOT NULL,
    offer_id VARCHAR(255),

    -- Context
    location VARCHAR(100),
    surface_type VARCHAR(100),

    -- Timing
    shown_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    timezone VARCHAR(50),

    -- A/B Test
    experiment_id VARCHAR(255),
    cohort_id VARCHAR(255),

    -- Attribution
    utm_source VARCHAR(255),
    utm_campaign VARCHAR(255),
    referrer VARCHAR(1024),

    -- Analytics
    session_id VARCHAR(255),
    ip_address INET,
    user_agent TEXT,

    -- Metadata
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Audit
    sync_status VARCHAR(50) DEFAULT 'pending', -- pending, synced, failed
    synced_to_mixpanel_at TIMESTAMP,
    synced_to_posthog_at TIMESTAMP
);

CREATE INDEX idx_impressions_user_time ON offer_impressions(user_id, shown_at DESC);
CREATE INDEX idx_impressions_slot ON offer_impressions(slot_id, shown_at DESC);
CREATE INDEX idx_impressions_variant ON offer_impressions(variant_id, shown_at DESC);
CREATE INDEX idx_impressions_sync_status ON offer_impressions(sync_status)
  WHERE sync_status = 'pending';
```

**Retention:** 90 days (configurable)
**Volume Estimate:** 100K-1M impressions/day (scales with offer_slots)

---

### 2. Offer Conversions Table

Tracks conversions attributed to offer impressions.

```sql
CREATE TABLE offer_conversions (
    id BIGSERIAL PRIMARY KEY,
    impression_id BIGINT REFERENCES offer_impressions(id),

    user_id VARCHAR(255) NOT NULL,
    slot_id VARCHAR(255) NOT NULL,
    variant_id VARCHAR(255) NOT NULL,
    offer_id VARCHAR(255),

    -- Conversion Event
    conversion_event VARCHAR(255) NOT NULL,  -- subscription_created, upgrade, etc.
    conversion_value_usd DECIMAL(12, 2),

    -- Attribution Window
    attributed_at TIMESTAMP NOT NULL,
    attribution_window_hours INT DEFAULT 72,

    -- Verification
    verified BOOLEAN DEFAULT FALSE,
    verification_source VARCHAR(100),  -- webhook, api_audit, manual

    -- Metadata
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Analytics
    session_id VARCHAR(255),

    -- Audit
    sync_status VARCHAR(50) DEFAULT 'pending',
    synced_to_mixpanel_at TIMESTAMP,
    synced_to_posthog_at TIMESTAMP
);

CREATE INDEX idx_conversions_user ON offer_conversions(user_id, conversion_event);
CREATE INDEX idx_conversions_impression ON offer_conversions(impression_id);
CREATE INDEX idx_conversions_attribution ON offer_conversions(slot_id, conversion_event);
CREATE INDEX idx_conversions_sync_status ON offer_conversions(sync_status)
  WHERE sync_status = 'pending';
```

**Retention:** 365 days (for revenue tracking)
**Volume Estimate:** 1K-100K conversions/day

---

### 3. Offer Dismissals Table

Tracks user dismissals (important for targeting rules).

```sql
CREATE TABLE offer_dismissals (
    id BIGSERIAL PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    slot_id VARCHAR(255) NOT NULL,
    variant_id VARCHAR(255) NOT NULL,

    -- Dismissal Context
    dismissed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    timezone VARCHAR(50),

    -- Session Context
    session_id VARCHAR(255),
    ip_address INET,

    -- Reason (if captured)
    dismissal_reason VARCHAR(255),

    -- Metadata
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Audit
    sync_status VARCHAR(50) DEFAULT 'pending',
    synced_to_mixpanel_at TIMESTAMP,
    synced_to_posthog_at TIMESTAMP
);

CREATE INDEX idx_dismissals_user_slot ON offer_dismissals(user_id, slot_id);
CREATE INDEX idx_dismissals_time ON offer_dismissals(dismissed_at DESC);
CREATE INDEX idx_dismissals_sync_status ON offer_dismissals(sync_status)
  WHERE sync_status = 'pending';
```

**Retention:** 90 days
**Volume Estimate:** 10K-100K dismissals/day

---

### 4. Analytics Events Table

Event stream for real-time analytics pipeline.

```sql
CREATE TABLE analytics_events (
    id BIGSERIAL PRIMARY KEY,
    event_type VARCHAR(255) NOT NULL,  -- impression, click, conversion, dismissal
    event_timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Entity References
    user_id VARCHAR(255),
    slot_id VARCHAR(255),
    variant_id VARCHAR(255),
    offer_id VARCHAR(255),

    -- Event Properties (JSON for flexibility)
    event_properties JSONB,

    -- User Context
    session_id VARCHAR(255),
    ip_address INET,
    user_agent TEXT,
    timezone VARCHAR(50),

    -- Attribution
    utm_params JSONB,

    -- Metadata
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- Audit
    source VARCHAR(50) DEFAULT 'offer_slots',
    sync_status VARCHAR(50) DEFAULT 'pending'
);

CREATE INDEX idx_events_type_time ON analytics_events(event_type, event_timestamp DESC);
CREATE INDEX idx_events_user ON analytics_events(user_id, event_timestamp DESC);
CREATE INDEX idx_events_slot ON analytics_events(slot_id, event_timestamp DESC);
CREATE INDEX idx_events_sync_status ON analytics_events(sync_status)
  WHERE sync_status = 'pending';

-- Partitioning strategy (for large volumes)
-- ALTER TABLE analytics_events PARTITION BY RANGE (DATE_TRUNC('month', event_timestamp));
```

**Retention:** 30 days (archived to cold storage after)
**Volume Estimate:** 1M+ events/day (all event types)

---

### 5. User Sessions Table

Session context for attribution and cohort analysis.

```sql
CREATE TABLE user_sessions (
    id BIGSERIAL PRIMARY KEY,
    user_id VARCHAR(255) NOT NULL,
    session_id VARCHAR(255) UNIQUE NOT NULL,

    -- Session Timing
    started_at TIMESTAMP NOT NULL,
    ended_at TIMESTAMP,
    duration_seconds INT,

    -- Session Context
    ip_address INET,
    user_agent TEXT,
    timezone VARCHAR(50),

    -- Entry/Exit
    entry_url VARCHAR(2048),
    entry_utm_source VARCHAR(255),
    entry_utm_campaign VARCHAR(255),

    -- User Properties (captured at session start)
    plan VARCHAR(100),
    automation_count INT,
    account_age_days INT,

    -- Metadata
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_sessions_user ON user_sessions(user_id, started_at DESC);
CREATE INDEX idx_sessions_id ON user_sessions(session_id);
CREATE INDEX idx_sessions_time ON user_sessions(started_at DESC);
```

**Retention:** 90 days
**Volume Estimate:** 100K-1M sessions/day

---

### 6. Metrics Aggregations Table

Pre-aggregated hourly and daily metrics for dashboard performance.

```sql
CREATE TABLE metrics_aggregations (
    id BIGSERIAL PRIMARY KEY,
    metric_date DATE NOT NULL,
    metric_hour INT,  -- 0-23, NULL for daily rollups

    -- Slot Metrics
    slot_id VARCHAR(255) NOT NULL,
    variant_id VARCHAR(255),

    -- Counts
    impressions_count INT DEFAULT 0,
    clicks_count INT DEFAULT 0,
    dismissals_count INT DEFAULT 0,
    conversions_count INT DEFAULT 0,

    -- Revenue
    conversion_value_usd DECIMAL(12, 2) DEFAULT 0,

    -- Rates
    click_through_rate DECIMAL(5, 4),
    conversion_rate DECIMAL(5, 4),
    dismissal_rate DECIMAL(5, 4),

    -- Engagement
    avg_time_to_click_seconds INT,
    avg_time_to_conversion_seconds INT,

    -- Cohort Analysis
    unique_users INT,
    repeat_users INT,

    -- A/B Test Metrics
    variant_a_conversions INT,
    variant_b_conversions INT,
    statistical_significance DECIMAL(5, 4),  -- p-value

    -- Metadata
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX idx_agg_daily ON metrics_aggregations(metric_date, slot_id, variant_id)
  WHERE metric_hour IS NULL;
CREATE UNIQUE INDEX idx_agg_hourly ON metrics_aggregations(metric_date, metric_hour, slot_id, variant_id)
  WHERE metric_hour IS NOT NULL;
CREATE INDEX idx_agg_slot ON metrics_aggregations(slot_id, metric_date DESC);
```

**Retention:** 2 years (for trend analysis)
**Volume Estimate:** ~10K rows/day

---

## Analytics Bridge Integration

### Mixpanel Integration

```python
# DevAge/infrastructure/analytics_bridge.py

class MixpanelBridge:
    """
    Syncs offer impressions, conversions, and dismissals to Mixpanel.
    Batches updates for efficiency.
    """

    def __init__(self, mixpanel_token: str, batch_size: int = 100):
        self.client = Mixpanel(mixpanel_token)
        self.batch_size = batch_size

    def sync_impressions(self, batch_limit: int = 1000):
        """Sync pending impressions to Mixpanel."""
        # Query impressions where sync_status = 'pending' LIMIT batch_limit
        # For each impression:
        #   - client.track_event(user_id, 'offer_shown', properties)
        #   - Update sync_status = 'synced', synced_to_mixpanel_at = NOW()
        pass

    def sync_conversions(self, batch_limit: int = 1000):
        """Sync conversions to Mixpanel."""
        # Similar pattern as impressions
        pass

    def sync_user_properties(self, user_id: str):
        """Update user properties in Mixpanel."""
        # Fetch user's latest plan, automation_count, etc.
        # client.people_set(user_id, properties)
        pass
```

### PostHog Integration

```python
class PostHogBridge:
    """
    Syncs events to PostHog for session replay and cohort analysis.
    """

    def __init__(self, posthog_api_key: str, posthog_host: str):
        self.client = PostHog(posthog_api_key, host=posthog_host)

    def sync_event(self, event: Dict[str, Any]):
        """Sync single event to PostHog."""
        # self.client.capture(user_id, event_name, properties)
        pass

    def create_cohorts(self):
        """Create cohorts in PostHog."""
        # Users who saw offer in last 7 days
        # Users who converted after offer
        # etc.
        pass
```

---

## Real-Time Metrics Pipeline

### Architecture

```
offer_slots.py (track_impression/click/dismiss/convert)
    ↓
PostgreSQL tables (offer_impressions, offer_conversions, etc.)
    ↓
Analytics Bridge (MixpanelBridge, PostHogBridge)
    ↓
Mixpanel / PostHog (real-time dashboards)
    ↓
metrics_aggregations (hourly/daily rollups)
    ↓
Dashboard (Metabase, Grafana, etc.)
```

### Sync Schedule

- **Impressions/Dismissals:** Real-time (max 5s latency)
- **Conversions:** Every 1 minute (with 72-hour attribution window)
- **Hourly Rollups:** Every 2 hours
- **Daily Rollups:** Every 6 hours

---

## Success Criteria (ADSM Phase X)

| Criterion | Target | Status |
|-----------|--------|--------|
| **Database Schema** | All 6 tables created | ⏳ |
| **Indexes Created** | All 15+ indexes | ⏳ |
| **Mixpanel Integration** | Sync pipeline operational | ⏳ |
| **PostHog Integration** | Event tracking active | ⏳ |
| **Integration Tests** | All passing | ⏳ |
| **Performance** | <100ms P95 latency | ⏳ |
| **Durability** | 99.9% sync success rate | ⏳ |

---

## Implementation Checklist for Team Beta (200 Sessions)

### Phase X (Execution) - 6-8 Hours

#### Hour 1-2: Database Setup
- [ ] Create PostgreSQL database (or use existing)
- [ ] Create all 6 table schemas
- [ ] Create all indexes (15+)
- [ ] Validate schema with `\dt` and `\di`

#### Hour 2-3: Analytics Bridges
- [ ] Implement MixpanelBridge class
- [ ] Implement PostHogBridge class
- [ ] Implement batch sync logic
- [ ] Add error handling and retry logic

#### Hour 3-5: Integration with offer_slots.py
- [ ] Modify `track_impression()` to insert to offer_impressions
- [ ] Modify `track_click()` to log to analytics_events
- [ ] Modify `track_dismiss()` to insert to offer_dismissals
- [ ] Modify `track_conversion()` to insert to offer_conversions
- [ ] Add async bridge calls (non-blocking)

#### Hour 5-6: Metrics Pipeline
- [ ] Create metrics aggregation job (hourly/daily)
- [ ] Implement Mixpanel sync schedule
- [ ] Implement PostHog sync schedule
- [ ] Add monitoring and alerting

#### Hour 6-8: Testing & Validation
- [ ] Write integration tests
- [ ] Test full offer flow end-to-end
- [ ] Verify data appears in Mixpanel/PostHog
- [ ] Validate metrics aggregations
- [ ] Performance testing (load testing)

---

## Guardrails Enforced

### Hard Constraints (Non-Negotiable)
- **Data Durability:** All conversions persisted before response
- **PII Protection:** No PII in event properties (use user_id only)
- **Sync Reliability:** ≥99.9% sync success rate
- **Performance:** <100ms P95 latency for writes

### Soft Constraints (Performance Goals)
- **Sync Latency:** <5s for impressions, <60s for conversions
- **Query Performance:** <500ms for dashboard queries
- **Storage:** Archival after 90 days

---

## References

### Configuration
- **Database Host:** `$POSTGRES_HOST` (env var)
- **Database Name:** `aican_offer_slots`
- **User:** `offer_slots_app` (with minimal privileges)
- **Mixpanel Token:** `$MIXPANEL_TOKEN`
- **PostHog API Key:** `$POSTHOG_API_KEY`

### Related PRs
- Team Alpha: PR #2089 (Test coverage)
- Team Gamma: H61 Lead Scoring Agent implementation

---

## Versioning

- **Version:** 1.0
- **Created:** 2025-11-15T10:50:00Z
- **Authority:** GG (Lead Strategist)
- **Status:** ADSM Phase X - Implementation Specification Ready

---

**Correlation ID:** team-beta-postgresql-analytics-v1
**Team:** Beta (200 CC sessions)
**Mission:** Implement PostgreSQL backend and analytics infrastructure for Offer Slots Framework
