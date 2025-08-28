# Eventing Architecture

This document outlines the event-sourced backbone for AiCan. The event bus ensures that every material change in the domain emits a durable event carrying metadata such as `event_id`, `tenant_id`, `actor_id`, `timestamp` and `trace_id`. All events are persisted in an event store that supports replay for rebuilding state and auditability.

## Event Bus

- The platform uses a distributed messaging system (Kafka, Redpanda or NATS) to provide durability, ordering and scalability.
- Each domain event is published to a topic named after its entity type (e.g. `risk.events`, `control.events`).
- Events include metadata: `event_id`, `tenant_id`, `actor_id`, `timestamp`, `trace_id`, `schema_version`.

## Event Store

- All events are appended to an immutable log. Services read events to build materialized views rather than storing their own state.
- The event store is versioned; when schemas evolve, new versioned topics are introduced and consumers migrate accordingly.

## Publishers and Subscribers

- Domain services emit events via a publishing middleware. Every state change results in one or more events persisted to the bus and store.
- Consumers subscribe to topics to maintain read models (e.g. risk aggregates, control statuses) and trigger downstream workflows (such as notifications or analytics).

## Replay and Audit

- The event store supports replaying events from any point in time to reconstruct state for debugging, migration or compliance investigations.
- Audit export tools produce CSV/JSON logs of events with metadata, enabling compliance teams to verify actions and trace data lineage.

## Versioning & Schema Management

- Each event type is defined by an Avro/JSON schema, checked into version control.
- Backward- and forward-compatible changes follow a formal versioning policy. Breaking changes require new event types or schema versions.

