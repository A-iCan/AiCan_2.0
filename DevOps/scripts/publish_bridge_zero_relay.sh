#!/usr/bin/env bash
# Publish Bridge Zero-Relay Directives
# Wrapper script for outbox_to_inbox.py with environment setup

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

# Default environment variables
export BRIDGE_HMAC_SECRET="${BRIDGE_HMAC_SECRET:-}"
export SIGN_FORMAT="${SIGN_FORMAT:-hex}"
export PUBLISHER_SOURCE="${PUBLISHER_SOURCE:-publisher/v22}"
export PUBLISHER_LANE="${PUBLISHER_LANE:-hmac}"
export OUTBOX_MAX_LINES="${OUTBOX_MAX_LINES:-50}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "=== Bridge Zero-Relay Publisher (v22) ==="
echo "Repo root: $REPO_ROOT"
echo ""

# Check required secret
if [[ -z "$BRIDGE_HMAC_SECRET" ]]; then
    echo -e "${RED}Error: BRIDGE_HMAC_SECRET environment variable is required${NC}"
    echo "Set it with: export BRIDGE_HMAC_SECRET='your-secret'"
    exit 1
fi

# Check if outbox file exists
OUTBOX_FILE="$REPO_ROOT/DevAge/bus/outbox/github_directives.jsonl"
if [[ ! -f "$OUTBOX_FILE" ]]; then
    echo -e "${YELLOW}Warning: Outbox file not found: $OUTBOX_FILE${NC}"
    echo "Creating empty outbox file..."
    mkdir -p "$(dirname "$OUTBOX_FILE")"
    touch "$OUTBOX_FILE"
fi

# Check if publisher script exists
PUBLISHER_SCRIPT="$REPO_ROOT/DevAge/scripts/outbox_to_inbox.py"
if [[ ! -f "$PUBLISHER_SCRIPT" ]]; then
    echo -e "${RED}Error: Publisher script not found: $PUBLISHER_SCRIPT${NC}"
    exit 1
fi

# Parse command line arguments
DRY_RUN=""
while [[ $# -gt 0 ]]; do
    case $1 in
        --dry-run)
            DRY_RUN="--dry-run"
            echo -e "${YELLOW}Running in DRY-RUN mode (no files will be written)${NC}"
            shift
            ;;
        --max-lines)
            export OUTBOX_MAX_LINES="$2"
            shift 2
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --dry-run       Show what would be done without writing files"
            echo "  --max-lines N   Process last N lines from outbox (default: 50)"
            echo "  --help          Show this help message"
            echo ""
            echo "Environment variables:"
            echo "  BRIDGE_HMAC_SECRET   (required) Secret for HMAC signing"
            echo "  SIGN_FORMAT          Signature format: 'hex' or 'b64' (default: hex)"
            echo "  PUBLISHER_SOURCE     Source identifier (default: publisher/v22)"
            echo "  PUBLISHER_LANE       Lane identifier (default: hmac)"
            echo "  OUTBOX_MAX_LINES     Lines to process (default: 50)"
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Display configuration
echo "Configuration:"
echo "  Sign format: $SIGN_FORMAT"
echo "  Source: $PUBLISHER_SOURCE"
echo "  Lane: $PUBLISHER_LANE"
echo "  Max lines: $OUTBOX_MAX_LINES"
echo ""

# Run publisher
echo "Running publisher..."
cd "$REPO_ROOT"

if python3 "$PUBLISHER_SCRIPT" $DRY_RUN --max-lines "$OUTBOX_MAX_LINES"; then
    echo -e "${GREEN}✓ Publisher completed successfully${NC}"
    
    # Show summary of inbox files if not dry-run
    if [[ -z "$DRY_RUN" ]]; then
        INBOX_DIR="$REPO_ROOT/bridge/inbox"
        if [[ -d "$INBOX_DIR" ]]; then
            FILE_COUNT=$(find "$INBOX_DIR" -name "*.json" | wc -l)
            echo ""
            echo "Inbox summary:"
            echo "  Directory: $INBOX_DIR"
            echo "  Total files: $FILE_COUNT"
        fi
    fi
    
    exit 0
else
    echo -e "${RED}✗ Publisher failed${NC}"
    exit 1
fi
