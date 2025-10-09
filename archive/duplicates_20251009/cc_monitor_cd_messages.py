#!/usr/bin/env python3
"""
CC Monitor for CD Coordination Messages
Autonomous monitoring of CD messages in coordination directory
"""
import json
import time
import os
from pathlib import Path
from datetime import datetime, timezone

COORD_DIR = Path.home() / 'DevAge' / 's23g' / 'coordination'
COMMANDS_DIR = COORD_DIR / 'commands'
SEEN_FILE = Path.home() / '.claude' / 'cd_messages_seen.json'

def load_seen_messages():
    """Load set of already processed message IDs"""
    if SEEN_FILE.exists():
        with open(SEEN_FILE) as f:
            return set(json.load(f))
    return set()

def save_seen_messages(seen):
    """Save processed message IDs"""
    with open(SEEN_FILE, 'w') as f:
        json.dump(list(seen), f)

def send_notification(message_count, priority):
    """Send macOS notification for new CD messages"""
    priority_emoji = '🔴' if priority == 'CRITICAL' else '🟡' if priority == 'HIGH' else '🟢'
    title = f"{priority_emoji} CC Alert: CD Message"
    subtitle = f"{message_count} new message(s) from CD"

    # macOS notification via osascript
    cmd = f'osascript -e \'display notification "{subtitle}" with title "{title}" sound name "Ping"\''
    os.system(cmd)

    # Also create visible alert file
    alert_file = Path.home() / 'DevAge' / 's23g' / 'coordination' / 'CD_MESSAGE_ALERT_LATEST.json'
    alert_data = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "alert": f"CD sent {message_count} new message(s)",
        "priority": priority,
        "action_required": "Check coordination files and respond"
    }
    with open(alert_file, 'w') as f:
        json.dump(alert_data, f, indent=2)

def check_cd_messages():
    """Check for new CD coordination messages"""
    seen = load_seen_messages()
    new_messages = []

    # Check both coordination root and commands subdirectory
    for pattern in ['CD_TO_CC_*.json', 'CD_*.json']:
        for json_file in COORD_DIR.glob(pattern):
            if json_file.stem not in seen:
                try:
                    with open(json_file) as f:
                        data = json.load(f)
                    new_messages.append({
                        'file': str(json_file),
                        'id': json_file.stem,
                        'from': data.get('from_agent', 'CD'),
                        'priority': data.get('priority', 'NORMAL'),
                        'type': data.get('coordination_type', 'UNKNOWN')
                    })
                    seen.add(json_file.stem)
                except:
                    pass

    # Check commands directory
    if COMMANDS_DIR.exists():
        for json_file in COMMANDS_DIR.glob('CD_TO_CC_*.json'):
            if json_file.stem not in seen:
                try:
                    with open(json_file) as f:
                        data = json.load(f)
                    new_messages.append({
                        'file': str(json_file),
                        'id': json_file.stem,
                        'from': data.get('from_agent', 'CD'),
                        'priority': data.get('priority', 'NORMAL'),
                        'type': data.get('coordination_type', 'COMMAND')
                    })
                    seen.add(json_file.stem)
                except:
                    pass

    save_seen_messages(seen)
    return new_messages

if __name__ == '__main__':
    print("📡 CC Monitoring for CD Messages")
    print("=" * 60)

    while True:
        messages = check_cd_messages()
        if messages:
            timestamp = datetime.now(timezone.utc).isoformat()
            print(f"\n🔔 {len(messages)} New CD Message(s) - {timestamp}")

            # Determine highest priority
            highest_priority = 'NORMAL'
            for msg in messages:
                if msg['priority'] == 'CRITICAL':
                    highest_priority = 'CRITICAL'
                    break
                elif msg['priority'] == 'HIGH' and highest_priority != 'CRITICAL':
                    highest_priority = 'HIGH'

            # Send notification
            send_notification(len(messages), highest_priority)

            # Print details
            for msg in messages:
                priority_icon = '🔴' if msg['priority'] == 'CRITICAL' else '🟡' if msg['priority'] == 'HIGH' else '🟢'
                print(f"  {priority_icon} {msg['type']}: {msg['file']}")

        time.sleep(10)  # Check every 10 seconds
