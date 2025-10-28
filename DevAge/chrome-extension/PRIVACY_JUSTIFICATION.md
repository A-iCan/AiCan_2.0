# Privacy & Permissions Justification

## Alarms Permission Justification

**Permission:** `alarms`

**Usage:** The extension uses Chrome's `alarms` API to schedule periodic heartbeat pings to our monitoring service. This allows the extension to maintain connection health and uptime metrics without violating Chrome's Manifest V3 restrictions on long-running background processes.

**Specific Implementation:**
- Creates a periodic alarm every 5 minutes (chrome.alarms.create('aican-heartbeat', { periodInMinutes: 5 }))
- Sends heartbeat data to https://devage-api.vercel.app/api/heartbeat
- No personal data is collected or sent - only system telemetry (timestamp, extension version, session ID)
- User has full control: can disable extension anytime to stop heartbeats

**Why Required:**
- Manifest V3 prohibits long-running background processes (setInterval, setTimeout)
- `alarms` API is the CWS-approved alternative for scheduled tasks
- Necessary for operational health monitoring per SOP §5.2

**Data Sent:**
```json
{
  "heartbeat_id": "uuid",
  "timestamp": "ISO8601",
  "extension_version": "1.2.3"
}
```

No personal data, no browsing history, no captured content is sent via heartbeat.

---

## Tabs Permission Justification

**Permission:** `tabs`

**Usage:** Required to:
- Query active tabs to determine which page the user wants to capture
- Detect when tabs are loaded (tab completion detection)
- Send messages to content scripts for start/stop capture commands

**Why Required:** Cannot access tab information without this permission.

---

## Scripting Permission Justification

**Permission:** `scripting`

**Usage:** Required to inject the content script (`src/content/main.js`) into web pages for capture functionality.

**Why Required:** Cannot execute capture logic on user-selected pages without this permission.

---

## Storage Permission Justification

**Permission:** `storage`

**Usage:** Required to:
- Store user's license key (Gumroad)
- Store dev mode preference
- Store telemetry events locally before upload
- Persist user preferences

**Why Required:** Cannot save user settings and credentials without this permission.

---

## Summary

All 4 permissions are necessary and directly used by the extension's core functionality. No unused permissions are declared.
