# AiCan 2.0 Message Bus Examples

This document provides examples of messages used in the AiCan 2.0 message bus. The message bus is the primary communication channel between the various agents in the system, and it follows the C³ (Coordination intent -> execute -> status) protocol. All messages must adhere to the standards outlined in SOP v24.1.

## C³ Protocol

The C³ protocol is a three-step process for coordinating actions between agents:

1.  **Coordination Intent:** An agent broadcasts a message indicating its intent to perform an action.
2.  **Execute:** The designated agent executes the action.
3.  **Status:** The agent broadcasts a message with the status of the action.

## Message Structure

All messages on the bus are JSON objects with a common set of fields:

*   `from`: The name of the agent sending the message.
*   `to`: The name of the agent(s) the message is intended for. Can be "ALL" for broadcast messages.
*   `priority`: The priority of the message (e.g., "P1").
*   `sop`: The version of the SOP the message adheres to (e.g., "v24.1").
*   `type`: The type of the message (e.g., "COORDINATION", "STATUS").
*   `ts`: An ISO 8601 timestamp in UTC.
*   `correlation_id`: A unique identifier for the message chain.
*   `stream`: The stream the message belongs to (e.g., "orchestration").
*   `payload`: A JSON object containing the message-specific data.
*   `verification`: A JSON object containing verification information.

## Message Examples

### COORDINATION Message

A `COORDINATION` message is used to signal the intent to execute a plan.

```json
{
    "from": "Autonomous Orchestrator",
    "to": ["ALL"],
    "priority": "P1",
    "sop": "v24.1",
    "type": "COORDINATION",
    "ts": "2025-11-04T22:47:14.730480Z",
    "correlation_id": "auto-1234567890ab",
    "stream": "orchestration",
    "payload": {
        "intent": "execute",
        "plan": {
            "received": "2025-11-04T22:47:14.730480Z",
            "action": "conflict_check"
        }
    },
    "verification": {
        "mvg_timestamp": "2025-11-04T22:47:14.730480Z",
        "freshness_seconds": 0
    }
}
```

### STATUS Message

A `STATUS` message is used to report the result of an executed action.

```json
{
    "from": "Autonomous Orchestrator",
    "to": ["ALL"],
    "priority": "P1",
    "sop": "v24.1",
    "type": "STATUS",
    "ts": "2025-11-04T22:47:44.730480Z",
    "correlation_id": "auto-1234567890ab",
    "stream": "orchestration",
    "payload": {
        "result": {
            "ran": {
                "target": "jules_job",
                "ok": true,
                "artifact": "run://link"
            }
        },
        "checks": {
            "p0_security": true,
            "p1_perf": true,
            "p2_quality": true
        }
    },
    "verification": {
        "mvg_timestamp": "2025-11-04T22:47:44.730480Z",
        "freshness_seconds": 0
    }
}
```
