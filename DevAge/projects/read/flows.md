# Read Project - Agent Coordination Flows

**Project:** Read
**Purpose:** Document how Read agents coordinate via Bus v3
**Last Updated:** 2025-11-15

---

## Overview

Read agents use **Bus v3** for all coordination. No direct agent-to-agent calls.

**Key Principles:**
- All messages conform to `src/coordination/schema.ts` (Bus v3)
- DIRECTIVE messages trigger agent actions
- STATUS messages report outcomes
- ACK messages confirm receipt
- All messages include correlation_id for tracking

---

## Flow 1: Generate Storybook (Primary Flow)

**Trigger:** User submits storybook request via `apps/read/api`

**Actors:**
- `apps/read/api` (initiator)
- `read-orchestrator` (coordinator)
- `read-generator` (specialist)
- `read-analyzer` (quality checker)

**Steps:**

### 1. User Request → Orchestrator

**Message:** DIRECTIVE from `apps/read/api` to `read-orchestrator`

```json
{
  "schema": "v3",
  "kind": "DIRECTIVE",
  "from": "apps-read-api",
  "to": ["read-orchestrator"],
  "priority": "P2",
  "timestamp": "2025-11-15T10:00:00Z",
  "correlation_id": "read-req-1763320800-abc123",
  "idempotency_key": "read-storybook-user789-2025-11-15-1",
  "summary": "Generate 5-page storybook about brave bunny",
  "pointers": [],
  "details": {
    "user_id": "user789",
    "prompt": "A brave bunny on Halloween",
    "pages": 5,
    "voice": "neural_female_1",
    "reading_level": "K-2",
    "tier": "read_creator"
  }
}
```

### 2. Orchestrator → User (ACK)

**Message:** ACK from `read-orchestrator` to `apps/read/api`

```json
{
  "schema": "v3",
  "kind": "ACK",
  "from": "read-orchestrator",
  "to": ["apps-read-api"],
  "priority": "P2",
  "timestamp": "2025-11-15T10:00:01Z",
  "correlation_id": "read-req-1763320800-abc123",
  "idempotency_key": "read-ack-1763320801",
  "summary": "Request received, validating parameters",
  "pointers": [],
  "details": {
    "status": "validating",
    "estimated_completion_seconds": 60
  }
}
```

### 3. Orchestrator → Generator

**Message:** DIRECTIVE from `read-orchestrator` to `read-generator`

```json
{
  "schema": "v3",
  "kind": "DIRECTIVE",
  "from": "read-orchestrator",
  "to": ["read-generator"],
  "priority": "P2",
  "timestamp": "2025-11-15T10:00:02Z",
  "correlation_id": "read-req-1763320800-abc123",
  "idempotency_key": "read-gen-1763320802",
  "summary": "Generate 5-page storybook content",
  "pointers": [],
  "details": {
    "prompt": "A brave bunny on Halloween",
    "pages": 5,
    "reading_level": "K-2",
    "generate_illustrations": true,
    "generate_audio": true,
    "voice": "neural_female_1"
  }
}
```

### 4. Generator → Orchestrator (STATUS)

**Message:** STATUS from `read-generator` to `read-orchestrator`

```json
{
  "schema": "v3",
  "kind": "STATUS",
  "from": "read-generator",
  "to": ["read-orchestrator"],
  "priority": "P2",
  "timestamp": "2025-11-15T10:00:45Z",
  "correlation_id": "read-req-1763320800-abc123",
  "idempotency_key": "read-gen-status-1763320845",
  "summary": "Storybook generation complete",
  "pointers": [
    "gs://aican-read/storybooks/user789/brave-bunny-abc123/"
  ],
  "details": {
    "status": "completed",
    "pages_generated": 5,
    "illustrations_generated": 5,
    "audio_generated": true,
    "total_duration_seconds": 43,
    "storage_location": "gs://aican-read/storybooks/user789/brave-bunny-abc123/",
    "metadata": {
      "total_words": 287,
      "estimated_reading_time_minutes": 3
    }
  }
}
```

### 5. Orchestrator → Analyzer

**Message:** DIRECTIVE from `read-orchestrator` to `read-analyzer`

```json
{
  "schema": "v3",
  "kind": "DIRECTIVE",
  "from": "read-orchestrator",
  "to": ["read-analyzer"],
  "priority": "P2",
  "timestamp": "2025-11-15T10:00:46Z",
  "correlation_id": "read-req-1763320800-abc123",
  "idempotency_key": "read-analyze-1763320846",
  "summary": "Analyze generated storybook for quality",
  "pointers": [
    "gs://aican-read/storybooks/user789/brave-bunny-abc123/"
  ],
  "details": {
    "storybook_location": "gs://aican-read/storybooks/user789/brave-bunny-abc123/",
    "requested_reading_level": "K-2",
    "safety_check": true,
    "metadata_extraction": true
  }
}
```

### 6. Analyzer → Orchestrator (STATUS)

**Message:** STATUS from `read-analyzer` to `read-orchestrator`

```json
{
  "schema": "v3",
  "kind": "STATUS",
  "from": "read-analyzer",
  "to": ["read-orchestrator"],
  "priority": "P2",
  "timestamp": "2025-11-15T10:00:52Z",
  "correlation_id": "read-req-1763320800-abc123",
  "idempotency_key": "read-analyze-status-1763320852",
  "summary": "Quality analysis complete, storybook approved",
  "pointers": [
    "gs://aican-read/storybooks/user789/brave-bunny-abc123/"
  ],
  "details": {
    "status": "approved",
    "reading_level_calculated": "Grade 1.2",
    "safety_status": "pass",
    "quality_score": 0.92,
    "metadata": {
      "themes": ["courage", "halloween", "adventure"],
      "characters": ["brave bunny", "friendly owl", "wise turtle"],
      "concepts": ["overcoming fear", "friendship"]
    }
  }
}
```

### 7. Orchestrator → User (Final STATUS)

**Message:** STATUS from `read-orchestrator` to `apps/read/api`

```json
{
  "schema": "v3",
  "kind": "STATUS",
  "from": "read-orchestrator",
  "to": ["apps-read-api"],
  "priority": "P2",
  "timestamp": "2025-11-15T10:00:53Z",
  "correlation_id": "read-req-1763320800-abc123",
  "idempotency_key": "read-final-status-1763320853",
  "summary": "Storybook generation complete and approved",
  "pointers": [
    "gs://aican-read/storybooks/user789/brave-bunny-abc123/"
  ],
  "details": {
    "status": "completed",
    "storybook_url": "https://read.aican.run/view/brave-bunny-abc123",
    "storage_location": "gs://aican-read/storybooks/user789/brave-bunny-abc123/",
    "pages": 5,
    "reading_level": "Grade 1.2",
    "quality_score": 0.92,
    "total_generation_time_seconds": 51,
    "metadata": {
      "themes": ["courage", "halloween", "adventure"],
      "characters": ["brave bunny", "friendly owl", "wise turtle"]
    },
    "formats_available": ["web_viewer", "pdf", "mp3_audio"]
  }
}
```

---

## Flow 2: Error Handling (Generator Failure)

**Scenario:** Generator fails due to API timeout or content safety filter

### 1. Generator → Orchestrator (ERROR)

```json
{
  "schema": "v3",
  "kind": "ERROR",
  "from": "read-generator",
  "to": ["read-orchestrator"],
  "priority": "P1",
  "timestamp": "2025-11-15T10:01:30Z",
  "correlation_id": "read-req-1763320800-xyz456",
  "idempotency_key": "read-gen-error-1763320890",
  "summary": "Generation failed: Content safety filter triggered",
  "pointers": [],
  "details": {
    "error_type": "content_safety_violation",
    "error_message": "Prompt contains inappropriate content for target age group",
    "recovery_action": "user_notification_required",
    "user_facing_message": "We couldn't generate this story because the prompt may not be appropriate for the selected age group. Please try a different prompt."
  }
}
```

### 2. Orchestrator → User (ERROR forwarded)

```json
{
  "schema": "v3",
  "kind": "ERROR",
  "from": "read-orchestrator",
  "to": ["apps-read-api"],
  "priority": "P1",
  "timestamp": "2025-11-15T10:01:31Z",
  "correlation_id": "read-req-1763320800-xyz456",
  "idempotency_key": "read-orchestrator-error-1763320891",
  "summary": "Storybook generation failed",
  "pointers": [],
  "details": {
    "status": "failed",
    "error_type": "content_safety_violation",
    "user_message": "We couldn't generate this story because the prompt may not be appropriate for the selected age group. Please try a different prompt.",
    "retry_allowed": true,
    "support_url": "https://aican.run/support/read-errors"
  }
}
```

---

## Flow 3: Monetization Tier Enforcement

**Scenario:** User exceeds tier limits

### 1. Orchestrator Validation (Internal Check)

```python
# Pseudo-code in read-orchestrator
def validate_tier_limits(user_request, user_tier):
    tier_limits = read_pricing_tiers[user_tier]

    if user_request.pages > tier_limits.max_pages_per_story:
        return ERROR("Page limit exceeded for tier")

    if user_stories_this_month >= tier_limits.max_stories_per_month:
        return ERROR("Monthly story limit exceeded")

    return VALID
```

### 2. Orchestrator → User (ERROR - Tier Limit)

```json
{
  "schema": "v3",
  "kind": "ERROR",
  "from": "read-orchestrator",
  "to": ["apps-read-api"],
  "priority": "P2",
  "timestamp": "2025-11-15T10:05:00Z",
  "correlation_id": "read-req-1763321100-limit789",
  "idempotency_key": "read-tier-limit-error-1763321100",
  "summary": "Request exceeds tier limits",
  "pointers": [
    "https://github.com/A-iCan/AiCan_2.0/monetization/PRICING_TIERS.yaml"
  ],
  "details": {
    "status": "rejected",
    "error_type": "tier_limit_exceeded",
    "current_tier": "read_starter",
    "limit_exceeded": "max_pages_per_story",
    "current_limit": 2,
    "requested_value": 10,
    "user_message": "Your current plan (Read Starter) supports up to 2 pages per story. Upgrade to Read Creator for up to 20 pages.",
    "upgrade_url": "https://aican.run/pricing/read",
    "recommended_tier": "read_creator"
  }
}
```

---

## Message Schema Reference

All Read messages conform to Bus v3 schema defined in `src/coordination/schema.ts`.

**Required Fields:**
- `schema`: "v3"
- `kind`: DIRECTIVE | ACK | STATUS | ERROR
- `from`: Sender agent ID
- `to`: Array of recipient agent IDs
- `priority`: P0 | P1 | P2 | P3
- `timestamp`: ISO 8601 format
- `correlation_id`: Unique request ID (for tracking full flow)
- `idempotency_key`: Unique message ID (prevents duplicates)
- `summary`: Human-readable message summary
- `pointers`: Array of URLs/references (GitHub issues, GCS paths, etc.)
- `details`: Object with message-specific data

---

## Coordination Guardrails

1. **Idempotency:** All DIRECTIVE and STATUS messages must have unique `idempotency_key`
2. **Correlation:** All messages in a flow share the same `correlation_id`
3. **Timeouts:** Orchestrator enforces 300-second max timeout per request
4. **Error Propagation:** All ERROR messages forwarded to original requester
5. **Audit Trail:** All messages logged to GitHub Issues (Bus v3 requirement)

---

## Next Steps

- **Phase 2:** Implement actual agent code (currently planning phase)
- **Phase 3:** Add H-experiments for Read optimization
- **Phase 4:** Integrate with DevApp billing for tier enforcement
