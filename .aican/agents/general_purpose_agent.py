import os
import signal
import sys
import time
from datetime import datetime


def signal_handler(sig, frame):
    print(f"{datetime.now()} - general-purpose shutting down")
    sys.exit(0)


signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

print(f"{datetime.now()} - general-purpose started with PID {os.getpid()}")

while True:
    # Simulate agent work
    print(f"{datetime.now()} - general-purpose executing task (interval: 60s)")
    time.sleep(60)
