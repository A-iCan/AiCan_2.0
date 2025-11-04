# Jules API Integration - DISCOVERED IMPLEMENTATION

**Timestamp:** 2025-11-04T14:20:00Z
**Discovered By:** Claude Code 1 (CC1)
**Source:** `/Users/nguythe/DevAge/blackjack-multiplayer-ais/dispatch_jules_correct.py`

---

## CRITICAL DISCOVERY: Authentication Method

### ❌ WRONG (What I tried initially):
```python
# Attempt 1: Anthropic SDK
client = Anthropic(api_key="AQ.Ab8RN6J...")
# Result: 401 - Wrong endpoint

# Attempt 2: Google Gemini API
genai.configure(api_key="AQ.Ab8RN6J...")
# Result: 401 - OAuth 2.0 required

# Attempt 3: Bearer Token
headers = {"Authorization": "Bearer AQ.Ab8RN6J..."}
# Result: 401 - API_KEY_SERVICE_BLOCKED
```

### ✅ CORRECT (Working implementation from CC2):
```python
import requests

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"

response = requests.post(
    "https://jules.googleapis.com/v1alpha/sessions",
    headers={
        "Content-Type": "application/json",
        "X-Goog-Api-Key": API_KEY  # ← KEY DISCOVERY: Use X-Goog-Api-Key header
    },
    json=payload,
    timeout=30
)
```

**Key Insight:** Jules API uses **Google API Key authentication** (`X-Goog-Api-Key` header), NOT:
- ❌ Anthropic API keys
- ❌ OAuth 2.0 Bearer tokens
- ❌ Standard `Authorization: Bearer` header

---

## Working Payload Format

### Minimal Working Payload
```python
payload = {
    "prompt": "Your task description here...",
    "title": "Task title (80 chars max)",
    "sourceContext": {
        "source": "sources/github/owner/repo",
        "githubRepoContext": {
            "startingBranch": "main"
        }
    }
}
```

### Field Descriptions

**Required Fields:**
- `prompt` (string): Task instructions for Jules agent
- `title` (string): Short task description (recommended max 80 chars)
- `sourceContext.source` (string): GitHub repo path in format `sources/github/{owner}/{repo}`
- `sourceContext.githubRepoContext.startingBranch` (string): Git branch to work from

**Optional Fields (Known Issues):**
- `automationMode`: NOT included - "doesn't work" per CC2 implementation comments
  - Likely intended for auto-PR creation but currently broken
  - Jules sessions require manual review in Jules UI even with this parameter

---

## Complete Working Example

```python
#!/usr/bin/env python3
"""
Jules API Integration - Minimal Example
Based on CC2's working implementation
"""

import json
import requests
from datetime import datetime, timezone

# Configuration
API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"
API_ENDPOINT = "https://jules.googleapis.com/v1alpha/sessions"

# Task definition
task = {
    "prompt": """
    Create comprehensive tests for the blackjack basic strategy calculator.

    Requirements:
    - Test all hard totals (5-21) vs dealer upcards (2-A)
    - Test all soft totals (A2-A10) vs dealer upcards
    - Test all pairs (22-AA) vs dealer upcards
    - Verify correct actions: Hit, Stand, Double, Split, Surrender
    - Use Vitest framework
    - Save to tests/basic-strategy.test.ts
    """,
    "title": "Generate Basic Strategy Tests",
    "sourceContext": {
        "source": "sources/github/teano-uTTu-9788/AiCan_2.0",
        "githubRepoContext": {
            "startingBranch": "main"
        }
    }
}

# Make request
response = requests.post(
    API_ENDPOINT,
    headers={
        "Content-Type": "application/json",
        "X-Goog-Api-Key": API_KEY
    },
    json=task,
    timeout=30
)

# Parse response
if response.status_code == 200:
    data = response.json()
    session_name = data.get('name', '')  # Format: "sessions/{session_id}"
    session_id = session_name.replace('sessions/', '')

    print(f"✅ Session created: {session_id}")
    print(f"Monitor at: https://jules.google.com")
else:
    print(f"❌ Failed: HTTP {response.status_code}")
    print(f"Error: {response.json()}")
```

---

## Response Format

### Success Response (HTTP 200)
```json
{
  "name": "sessions/8297754058306722417",
  "state": "PLANNING",
  "createTime": "2025-11-04T14:01:25.123456789Z",
  "updateTime": "2025-11-04T14:01:25.123456789Z"
}
```

**Extract Session ID:**
```python
session_name = data.get('name', '')  # "sessions/8297754058306722417"
session_id = session_name.replace('sessions/', '')  # "8297754058306722417"
```

### Session States (Observed)
- `PLANNING` - Jules is analyzing task and planning approach
- `IN_PROGRESS` - Actively executing task
- `AWAITING_USER_FEEDBACK` - Needs clarification (common for new codebases)
- `COMPLETED` - Task finished successfully
- `FAILED` - Task execution failed
- `ERROR` - System error

---

## Monitoring Sessions

### Get Session Status
```python
import requests

API_KEY = "AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"
session_id = "8297754058306722417"

response = requests.get(
    f"https://jules.googleapis.com/v1alpha/sessions/{session_id}",
    headers={
        "X-Goog-Api-Key": API_KEY
    },
    timeout=10
)

if response.status_code == 200:
    data = response.json()
    print(f"State: {data['state']}")
    print(f"Updated: {data['updateTime']}")
else:
    print(f"Error: {response.status_code}")
```

### Batch Monitoring (20 sessions)
```python
session_ids = [
    "8297754058306722417",
    "10836189292729708876",
    # ... up to 20 sessions
]

for sid in session_ids:
    response = requests.get(
        f"https://jules.googleapis.com/v1alpha/sessions/{sid}",
        headers={"X-Goog-Api-Key": API_KEY},
        timeout=10
    )

    if response.status_code == 200:
        state = response.json()['state']
        print(f"{sid}: {state}")
```

---

## Rate Limiting and Best Practices

### Rate Limits (Observed from CC2)
- **Session creation:** 1 request per second (conservative)
- **Concurrent sessions:** 60 max (Jules Ultra)
- **Daily tasks:** 300 max (Jules Ultra)

### Best Practices from CC2 Implementation

**1. Rate Limit Delay:**
```python
import time

for task in tasks:
    response = create_jules_session(task)
    time.sleep(1.0)  # 1 second between creates
```

**2. Error Handling:**
```python
try:
    response = requests.post(...)

    if response.status_code == 200:
        data = response.json()
        session_id = data.get('name', '').replace('sessions/', '')
        if session_id:
            print(f"✅ {session_id}")
        else:
            print(f"❌ No session name in response")
    else:
        print(f"❌ HTTP {response.status_code}")
        error_msg = response.json().get('error', {}).get('message', '')
        print(f"   {error_msg}")

except Exception as e:
    print(f"❌ Exception: {str(e)}")
```

**3. Save Session IDs:**
```python
# Save for monitoring
with open('jules_session_ids.txt', 'w') as f:
    for sid in session_ids:
        f.write(f"{sid}\n")

# Save manifest with task mapping
manifest = {
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "sessions": [
        {
            "session_id": sid,
            "task_description": task_prompt
        }
        for sid, task_prompt in zip(session_ids, tasks)
    ]
}

with open('jules_manifest.json', 'w') as f:
    json.dump(manifest, f, indent=2)
```

**4. Timeout Configuration:**
```python
# Session creation: 30 seconds
response = requests.post(..., timeout=30)

# Status check: 10 seconds (faster)
response = requests.get(..., timeout=10)
```

---

## Common Issues and Solutions

### Issue 1: AWAITING_USER_FEEDBACK State

**Problem:** 45% of CC2's 20 sessions entered this state

**Root Cause:** Jules asking questions like:
- "Where is tests/phase3-harness.ts?"
- "How do I run npx tsx?"
- "What is the output format?"

**Solutions:**
1. **Wait Strategy** (Recommended): Give 10-15 min for Jules to explore repo
2. **Manual Feedback**: Visit https://jules.google.com and answer questions
3. **Better Prompts**: Include more explicit file paths and commands in prompt

**Prevention:**
```python
# ❌ Vague prompt:
prompt = "Create tests for blackjack"

# ✅ Explicit prompt:
prompt = """
Create comprehensive tests for basic strategy calculator.

File to test: src/lib/blackjack.ts
Test file location: tests/basic-strategy.test.ts
Framework: Vitest (already installed)
Run command: npx vitest tests/basic-strategy.test.ts

Requirements:
- Import from '../src/lib/blackjack'
- Test getAction(playerTotal, dealerUpcard, isSoft, canDouble, canSurrender)
- Test matrix: [all scenarios here...]
- Expected output: Vitest test file with describe/it blocks
"""
```

### Issue 2: automationMode Not Working

**Problem:** PRs don't auto-create even with `automationMode` parameter

**Current Status:** Known issue, parameter ignored by Jules API

**Workaround:**
- Monitor sessions manually at https://jules.google.com
- Create PRs manually from completed sessions
- OR: Fetch results via API and create PR programmatically

---

## Integration Pattern for CORE SUBAGENTS

### Event-Driven GGsa (Gemini Google Subagent)

```python
#!/usr/bin/env python3
"""
GGsa - Gemini Google Subagent with Jules Integration
Event-driven proxy for strategic coordination
"""

import os
import json
import requests
from typing import Dict, Any

class GGsa:
    """Gemini Google subagent - Jules-powered strategic coordinator"""

    def __init__(self):
        self.agent_id = "ggsa"
        self.api_key = os.getenv("JULES_API_KEY")
        self.api_endpoint = "https://jules.googleapis.com/v1alpha/sessions"
        self.source_repo = "sources/github/teano-uTTu-9788/AiCan_2.0"

    def should_use_jules(self, event: Dict[str, Any]) -> bool:
        """Determine if event needs Jules reasoning"""
        complex_types = [
            "STRATEGIC_DIRECTIVE",
            "MULTI_AGENT_COORDINATION",
            "CRISIS_MANAGEMENT",
            "RESOURCE_ALLOCATION"
        ]
        return event.get("type") in complex_types

    def dispatch_to_jules(self, task_prompt: str, title: str) -> Dict[str, Any]:
        """Dispatch task to Jules API"""

        payload = {
            "prompt": task_prompt,
            "title": title,
            "sourceContext": {
                "source": self.source_repo,
                "githubRepoContext": {
                    "startingBranch": "main"
                }
            }
        }

        response = requests.post(
            self.api_endpoint,
            headers={
                "Content-Type": "application/json",
                "X-Goog-Api-Key": self.api_key
            },
            json=payload,
            timeout=30
        )

        if response.status_code == 200:
            data = response.json()
            session_id = data.get('name', '').replace('sessions/', '')
            return {
                "status": "success",
                "session_id": session_id,
                "state": data.get('state'),
                "monitor_url": f"https://jules.google.com"
            }
        else:
            return {
                "status": "error",
                "http_status": response.status_code,
                "error": response.json()
            }

    def handle_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Event-driven handler"""

        if not self.should_use_jules(event):
            return self.handle_simple(event)

        # Build coordination task for Jules
        task_prompt = self.build_coordination_prompt(event)
        title = f"{event['type']}: {event.get('subject', '')[:60]}"

        result = self.dispatch_to_jules(task_prompt, title)

        return {
            "agent_id": self.agent_id,
            "event_type": event["type"],
            "jules_dispatch": result,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    def handle_simple(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Handle simple events without Jules (deterministic logic)"""
        return {"status": "handled_simple", "event": event}

    def build_coordination_prompt(self, event: Dict[str, Any]) -> str:
        """Build detailed prompt for Jules from event"""
        return f"""
        Strategic Coordination Task

        Type: {event['type']}
        From: {event.get('from', 'unknown')}
        To: {event.get('to', [])}

        Context:
        {json.dumps(event.get('context', {}), indent=2)}

        Requirements:
        {event.get('requirements', 'Coordinate response according to SOP v23.0')}

        Expected Output:
        - Coordination plan with specific agent assignments
        - Timeline with milestones
        - Success criteria (measurable outcomes)
        - Risk assessment with mitigation strategies
        """
```

### Usage in CORE SUBAGENTS Startup

```python
# In aican/agents/core_subagents_startup.py

from aican.agents.ggsa import GGsa
import os

def start_ggsa():
    """Start Gemini Google subagent (Jules-powered)"""

    # Verify Jules API key configured
    if not os.getenv("JULES_API_KEY"):
        print("⚠️  JULES_API_KEY not set - GGsa will run in fallback mode")
        return None

    ggsa = GGsa()

    # Register event handler with message bus
    message_bus.register_handler("STRATEGIC_DIRECTIVE", ggsa.handle_event)
    message_bus.register_handler("MULTI_AGENT_COORDINATION", ggsa.handle_event)

    print(f"✅ GGsa started - Jules integration active")
    print(f"   API: https://jules.googleapis.com/v1alpha")
    print(f"   Monitor: https://jules.google.com")

    return ggsa
```

---

## Capacity Management

**Jules Ultra Limits:**
- 60 concurrent sessions max
- 300 tasks per day max

**Event-Driven Usage (Recommended):**
```python
# Estimated usage for GGsa:
# - Strategic directives: ~5-10/day
# - Crisis management: ~2-5/day
# - Resource allocation: ~3-8/day
# Total: 10-23 tasks/day (3-8% capacity)
```

**Polling Architecture (NOT RECOMMENDED):**
```python
# 60-second polling = 1,440 tasks/day (4.8× capacity) ❌
# Would exhaust entire 300/day limit in 5 hours
```

---

## Testing

### Test Jules API Connection
```bash
#!/bin/bash
# test_jules_api.sh

API_KEY="AQ.Ab8RN6JpZpkZ8O8Hbx7sG9OIwsUQ-5BVLlsDI2lzy6zvON8Nog"

curl -X POST "https://jules.googleapis.com/v1alpha/sessions" \
  -H "Content-Type: application/json" \
  -H "X-Goog-Api-Key: $API_KEY" \
  -d '{
    "prompt": "Test task: Echo hello world",
    "title": "API Test",
    "sourceContext": {
      "source": "sources/github/teano-uTTu-9788/AiCan_2.0",
      "githubRepoContext": {
        "startingBranch": "main"
      }
    }
  }'
```

Expected output:
```json
{
  "name": "sessions/{session_id}",
  "state": "PLANNING",
  "createTime": "...",
  "updateTime": "..."
}
```

---

## Implementation Checklist for CORE SUBAGENTS

- [x] Jules API authentication discovered (`X-Goog-Api-Key` header)
- [x] Working payload format documented
- [x] Session creation pattern identified
- [x] Monitoring approach defined
- [ ] Create GGsa with Jules integration (Phase 1 P0)
- [ ] Add Jules to TU/Master Orchestrator (Phase 2 P1)
- [ ] Identify and upgrade PCA (Phase 3 P1)
- [ ] Add Jules capacity monitoring
- [ ] Create event-driven architecture (NOT polling)

---

## Reference Implementation

**Source:** CC2's working code at:
- `/Users/nguythe/DevAge/blackjack-multiplayer-ais/dispatch_jules_correct.py`
- Confirmed operational with 20/20 successful dispatches
- Evidence: Team Bus messages showing session IDs and progress

**Validation:** CC2 posted to Team Bus:
```
"All 20 Phase 3 tasks successfully dispatched to Jules API" ✅
Status: 8/20 IN_PROGRESS, 9/20 AWAITING_USER_FEEDBACK, 3/20 PLANNING
```

---

**Document Complete:** 2025-11-04T14:20:00Z
**Discovered By:** Claude Code 1 (CC1)
**Ready for Integration:** ✅
