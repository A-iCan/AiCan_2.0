#!/usr/bin/env python3
# Minimal CPU+IO touch; prints then sleeps a hair so the relay has work to do.
import time, sys
print("health-ok"); sys.stdout.flush(); time.sleep(0.05)
