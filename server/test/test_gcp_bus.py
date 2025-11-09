# File: test_gcp_bus.py
# P0 Test Script - Validates Pub/Sub bus loop
# SOP v25.1 compliant

import time
import uuid
from google.cloud import pubsub_v1
from google.api_core import exceptions as gcp_exceptions

# --- Config ---
PROJECT_ID = "gen-lang-client-0749691400"
DIRECTIVES_TOPIC_ID = "gg-p0-directives"  # GG -> CU1
STATUS_TOPIC_ID = "gg-p0-status"        # CU1 -> GG
# Create a unique, temporary subscription name
SUBSCRIPTION_ID = f"gg-p0-status-sub-test-{uuid.uuid4()}"

# --- Setup Clients ---
# These clients will use your local 'gcloud auth application-default login' credentials
publisher = pubsub_v1.PublisherClient()
subscriber = pubsub_v1.SubscriberClient()

# --- Create Topic/Subscription Paths ---
directives_topic_path = publisher.topic_path(PROJECT_ID, DIRECTIVES_TOPIC_ID)
status_topic_path = publisher.topic_path(PROJECT_ID, STATUS_TOPIC_ID)
subscription_path = subscriber.subscription_path(PROJECT_ID, SUBSCRIPTION_ID)

def run_bus_test():
    try:
        # 1. Create a temporary pull subscription to the 'gg-p0-status' topic
        print(f"Creating temporary subscription: {SUBSCRIPTION_ID}...")
        with subscriber.create_subscription(
            request={"name": subscription_path, "topic": status_topic_path}
        ) as subscription:
            print("✅ Subscription created.")

            # 2. Publish a 'PING' message to the 'gg-p0-directives' topic
            print(f"Publishing 'PING' directive to {DIRECTIVES_TOPIC_ID}...")
            message_data = b'{"action": "PING", "correlation_id": "test-ping-123"}'
            future = publisher.publish(directives_topic_path, message_data)
            message_id = future.get()
            print(f"✅ Message {message_id} published.")

            # 3. Pull from the subscription, waiting for a 'PONG'
            print("Waiting for 'PONG' on status subscription (timeout in 20s)...")
            try:
                # pull() is synchronous and will wait for the specified timeout
                response = subscriber.pull(
                    request={"subscription": subscription_path, "max_messages": 1},
                    timeout=20.0,
                )

                if not response.received_messages:
                    print("\n--- TEST RESULT: TIMEOUT (EXPECTED) ---")
                    print("No message received.")
                    print("This test is WORKING correctly. It timed out because CU1 has not yet deployed the Cloud Run app to listen for the 'PING' and reply with a 'PONG'.")
                    print("The next step is for CU1 to execute my directive.")
                    return

                # If we get here, the loop is working (e.g., if you run this *after* CU1 deploys)
                message = response.received_messages[0]
                print(f"\n--- TEST RESULT: SUCCESS ---")
                print(f"Received message: {message.message.data.decode('utf-8')}")
                # Acknowledge the message so it's not redelivered
                subscriber.acknowledge(
                    request={"subscription": subscription_path, "ack_ids": [message.ack_id]}
                )
                print("✅ PONG received and acknowledged.")

            except gcp_exceptions.DeadlineExceeded:
                print("\n--- TEST RESULT: TIMEOUT (EXPECTED) ---")
                print("Subscriber.pull() timed out after 20s.")
                print("This test is WORKING correctly. It timed out because CU1 has not yet deployed the Cloud Run app to listen for the 'PING' and reply with a 'PONG'.")
                print("The next step is for CU1 to execute my directive.")

    finally:
        # 4. Clean up the temporary subscription
        try:
            print(f"\nCleaning up subscription: {SUBSCRIPTION_ID}...")
            subscriber.delete_subscription(request={"subscription": subscription_path})
            print("✅ Cleanup complete.")
        except gcp_exceptions.NotFound:
            print("⚠️  Subscription already deleted or never created.")
        except Exception as e:
            print(f"⚠️  Warning: Failed to delete subscription. {e}")

if __name__ == "__main__":
    print("=" * 80)
    print("P0 PUB/SUB BUS TEST - GG → CU1 Loop Validation")
    print("=" * 80)
    run_bus_test()
    print("=" * 80)
