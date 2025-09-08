import os
import signal
import sys
import time
from datetime import datetime


def signal_handler(sig, frame):
    print(f"{datetime.now()} - email-triage-assessor shutting down")
    sys.exit(0)


signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

print(f"{datetime.now()} - email-triage-assessor started with PID {os.getpid()}")

while True:
    # Simulate agent work
    print(f"{datetime.now()} - email-triage-assessor executing task (interval: 180s)")
    time.sleep(180)
