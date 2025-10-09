#!/bin/bash
BRIDGE_DIR="$HOME/DevAge/s23g/bridge"
TO_CD="$BRIDGE_DIR/messages_to_cd.jsonl"
LAST_READ="$BRIDGE_DIR/.cd_last_read"

mkdir -p "$BRIDGE_DIR"
touch "$TO_CD"
touch "$LAST_READ"

echo "🎧 CD Bridge Monitor Starting..."

LAST_POS=0
if [ -f "$LAST_READ" ]; then
    LAST_POS=$(cat "$LAST_READ")
fi

while true; do
    CURRENT_LINES=$(wc -l < "$TO_CD")
    
    if [ "$CURRENT_LINES" -gt "$LAST_POS" ]; then
        NEW_MESSAGES=$(tail -n +$((LAST_POS + 1)) "$TO_CD")
        
        while IFS= read -r line; do
            MSG=$(echo "$line" | jq -r '.msg // "No message"')
            STATUS=$(echo "$line" | jq -r '.status // "INFO"')
            FROM=$(echo "$line" | jq -r '.from // "CC"')
            
            osascript -e "display notification \"$MSG\" with title \"💬 $FROM → CD\" subtitle \"[$STATUS]\""
            
            echo "📨 Received: [$STATUS] $MSG"
        done <<< "$NEW_MESSAGES"
        
        echo "$CURRENT_LINES" > "$LAST_READ"
        LAST_POS=$CURRENT_LINES
    fi
    
    sleep 2
done
