from google.cloud import pubsub_v1
import json, time

PROJECT_ID = "gen-lang-client-0749691400"
STATUS_TOPIC = "gg-p0-status"
publisher = pubsub_v1.PublisherClient()
status_path = publisher.topic_path(PROJECT_ID, STATUS_TOPIC)

def post_status(payload: dict):
    payload.setdefault("schema","v3")
    payload.setdefault("priority","P0")
    payload.setdefault("idempotency_key", f"status-{int(time.time())}")
    data = json.dumps(payload).encode("utf-8")
    publisher.publish(status_path, data)
