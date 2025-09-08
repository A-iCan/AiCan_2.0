#!/usr/bin/env bash
# Source AiCan Dev platform environment
# Usage: source /Users/nguythe/AiCan_2.0/source_dev_env.sh

if [ -f "/Users/nguythe/AiCan_2.0/.env.dev" ]; then
    export $(cat /Users/nguythe/AiCan_2.0/.env.dev | grep -v '^#' | xargs)
    echo "✅ Loaded AiCan Dev platform environment"
    echo "📍 GPS: $GPS_ID ($GPS_ROLE)"
else
    echo "❌ Environment file not found: /Users/nguythe/AiCan_2.0/.env.dev"
    exit 1
fi
