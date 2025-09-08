#!/usr/bin/env python3
import json
import os
import time
from datetime import datetime


def track_session():
    session_data = {
        "user": os.getenv("USER", "unknown"),
        "start_time": datetime.now().isoformat(),
        "pid": os.getpid(),
        "ppid": os.getppid(),
        "terminal": os.getenv("TERM", "unknown"),
    }

    with open("/Users/nguythe/AiCan_2.0/logs/security/sessions.log", "a") as f:
        f.write(json.dumps(session_data) + "\n")


if __name__ == "__main__":
    track_session()
