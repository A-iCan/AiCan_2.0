# C³ (Coordination Cubed) Zsh Functions

**SOP v25.1** | **Team Bus: GitHub Issue #525**

## Installation

Add to your `~/.zshrc`:

```bash
# Load C³ Coordination Protocol functions
source ~/DevAge/.zshrc.c3
```

Or manually source:

```bash
source ~/DevAge/.zshrc.c3
```

## Usage

All commands use the `/` prefix:

```bash
/ read              # Read last 20 messages from Team Bus #525
/ ack "Message"     # Post ACK to Team Bus #525
/ status COMPLETE "Done"  # Post STATUS to Team Bus #525
/ exec npm test     # Execute command with tracking
/ loop "npm test"   # Full C³ loop
/ help              # Show help
```

## Features

✅ **Posts to GitHub Issue #525** (Team Bus SSOT)
✅ **SOP v25.1 compliant** (schema v3, proper correlation IDs)
✅ **Backward compatible** (also updates local bus file)
✅ **Full C³ protocol** (READ → ACK → EXECUTE → STATUS)

## Requirements

- GitHub CLI (`gh`) installed and authenticated
- Access to `A-iCan/AiCan_2.0` repository
- `jq` installed (for JSON parsing)

## Verification

```bash
# Check GitHub CLI auth
gh auth status

# Test read
/ read 5

# Test ACK
/ ack "Test message"
```

## Protocol Flow

```
PHASE 1: READ → Read Team Bus #525
PHASE 2: ACK → Post acknowledgment
PHASE 3: EXECUTE → Execute tasks
PHASE 7: STATUS → Post status update
```

All messages posted to GitHub Issue #525 with proper schema v3 format.
