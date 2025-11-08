#!/usr/bin/env python3
# billing/stripe_collector.py
"""
HTTP handler (WSGI-ish) that consumes USAGE_EVENT lines (or receives JSON POSTs)
and reports usage to Stripe as metered billing (one event == one unit).
Deploy behind Cloud Run / FastAPI, or run as cron to read logs and forward.

ENV:
  STRIPE_API_KEY
  STRIPE_PRICE_ID_AUTOMATION  # metered price id
  CUSTOMER_LOOKUP_TABLE       # JSON mapping agent_id->customer_id (or use DB)
"""
import json
import os
import sys
import time

import requests

STRIPE_KEY = os.environ.get("STRIPE_API_KEY", "")
PRICE = os.environ.get("STRIPE_PRICE_ID_AUTOMATION", "")
CUSTOMERS = json.loads(os.environ.get("CUSTOMER_LOOKUP_TABLE", "{}"))


def to_stripe_usage(customer_id: str, quantity: int, ts: int):
    return {
        "customer": customer_id,
        "timestamp": ts,
        "quantity": quantity,
        "action": "increment",
        "price": PRICE,
    }


def post_stripe(u):
    r = requests.post(
        "https://api.stripe.com/v1/usage_records",
        auth=(STRIPE_KEY, ""),
        data=u,
        timeout=15,
    )
    if r.status_code >= 300:
        print("STRIPE_FAIL", r.status_code, r.text)
    else:
        print("STRIPE_OK", r.json().get("id", ""))


def handle_usage_event(line: str):
    try:
        if not line.startswith("USAGE_EVENT "):
            return
        ev = json.loads(line.split(" ", 1)[1])
        agent = ev.get("agent_id")
        qty = int(ev.get("quantity", 1))
        ts = int(ev.get("ts", time.time()))
        cust = CUSTOMERS.get(agent)
        if not (cust and PRICE and STRIPE_KEY):
            return
        post_stripe(to_stripe_usage(cust, qty, ts))
    except Exception as e:
        print("COLLECTOR_ERR", str(e))


if __name__ == "__main__":
    # read from stdin log stream
    for line in sys.stdin:
        handle_usage_event(line.strip())
