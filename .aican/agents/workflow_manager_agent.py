import time
import os
import signal
import sys
from datetime import datetime


def signal_handler(sig, frame):
    print(f"{datetime.now()} - workflow-manager shutting down")
    sys.exit(0)


signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

print(f"{datetime.now()} - workflow-manager started with PID {os.getpid()}")

while True:
    # Simulate agent work
    print(f"{datetime.now()} - workflow-manager executing task (interval: 600s)")
    time.sleep(600)
