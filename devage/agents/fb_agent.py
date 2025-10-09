import time, json
from pathlib import Path
from datetime import datetime, timezone

class FBAgent:
    def __init__(self):
        self.root = Path('~/DevAge/s23g').expanduser()
        self.heartbeat = self.root / 'heartbeats' / 'fb_agent.json'
        
    def run(self):
        while True:
            hb = {
                'agent': 'fb_agent',
                'status': 'operational',
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            self.heartbeat.parent.mkdir(parents=True, exist_ok=True)
            self.heartbeat.write_text(json.dumps(hb, indent=2))
            time.sleep(120)

if __name__ == '__main__':
    FBAgent().run()
