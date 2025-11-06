import os, json, urllib.request

N8N_WEBHOOK = os.getenv("N8N_WEBHOOK_URL", "").strip()

def dispatch_to_n8n(payload: dict) -> dict:
    if not N8N_WEBHOOK:
        return {"success": False, "error": "N8N_WEBHOOK_URL not set"}
    req = urllib.request.Request(
        N8N_WEBHOOK,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return {"success": True, "status": r.status}
    except Exception as e:
        return {"success": False, "error": str(e)}

