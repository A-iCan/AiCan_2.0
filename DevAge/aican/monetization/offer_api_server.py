import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse
from datetime import datetime
from aican.monetization.offer_slots import OfferSlotEngine


ENGINE = OfferSlotEngine()
DEALS_FILE = os.path.join(os.path.dirname(__file__), "active_deals.json")


def _load_deals():
    if os.path.exists(DEALS_FILE):
        with open(DEALS_FILE, "r") as f:
            try:
                return json.load(f)
            except Exception:
                return []
    return []


def _save_deals(deals):
    with open(DEALS_FILE, "w") as f:
        json.dump(deals, f, indent=2)


class OfferHandler(BaseHTTPRequestHandler):
    def _set_headers(self, status=200, content_type="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self._set_headers(200)
            resp = {
                "status": "operational",
                "component": "OfferSlotEngine",
                "version": "1.0",
                "timestamp": datetime.utcnow().isoformat(),
            }
            self.wfile.write(json.dumps(resp).encode("utf-8"))
            return

        if parsed.path == "/api/deals":
            self._set_headers(200)
            self.wfile.write(json.dumps(_load_deals()).encode("utf-8"))
            return

        self._set_headers(404)
        self.wfile.write(json.dumps({"error": "Not found"}).encode("utf-8"))

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/offer/generate":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            try:
                data = json.loads(body or "{}")
            except Exception:
                self._set_headers(400)
                self.wfile.write(json.dumps({"error": "Invalid JSON"}).encode("utf-8"))
                return

            customer_id = data.get("customer_id")
            slot_type = data.get("slot_type", "standard")
            if not customer_id:
                self._set_headers(400)
                self.wfile.write(json.dumps({"error": "customer_id is required"}).encode("utf-8"))
                return

            offer = ENGINE.generate_offer_for_slot(customer_id, slot_type)
            deals = _load_deals()
            deal = {
                "id": f"deal_{int(datetime.utcnow().timestamp())}",
                "customer_id": customer_id,
                "offer": offer,
                "created_at": datetime.utcnow().isoformat(),
                "status": "pending",
            }
            deals.append(deal)
            _save_deals(deals)

            self._set_headers(200)
            self.wfile.write(json.dumps(deal).encode("utf-8"))
            return

        self._set_headers(404)
        self.wfile.write(json.dumps({"error": "Not found"}).encode("utf-8"))


def run(port: int = 5000):
    server_address = ("", port)
    httpd = HTTPServer(server_address, OfferHandler)
    print(f"🚀 OfferSlot API running on http://localhost:{port}")
    print(f"📊 Dashboard: http://localhost:{port}/api/deals")
    print("💰 Generate offer: POST /api/offer/generate")
    httpd.serve_forever()


if __name__ == "__main__":
    run(5000)


