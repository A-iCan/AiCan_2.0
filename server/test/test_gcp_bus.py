#!/usr/bin/env python3
"""
Test suite for Google Cloud Pub/Sub bus loop
Tests PING → PONG_STATUS loop

SOP v25.1 compliant
Framework: NNP, F2S2, H0M
"""

import json
import time
from google.cloud import pubsub_v1
from google.oauth2 import service_account
import os

PROJECT_ID = os.getenv('GCP_PROJECT_ID', 'gen-lang-client-0749691400')
DIRECTIVES_TOPIC = 'gg-p0-directives'
STATUS_TOPIC = 'gg-p0-status'
TIMEOUT_SECONDS = 10

def test_bus_loop():
    """Test PING → PONG_STATUS loop"""
    print("=" * 80)
    print("TEST: Pub/Sub Bus Loop (PING → PONG_STATUS)")
    print("=" * 80)
    
    # Initialize Pub/Sub clients
    publisher = pubsub_v1.PublisherClient()
    subscriber = pubsub_v1.SubscriberClient()
    
    directives_topic_path = publisher.topic_path(PROJECT_ID, DIRECTIVES_TOPIC)
    status_topic_path = subscriber.topic_path(PROJECT_ID, STATUS_TOPIC)
    
    # Create temporary subscription for status messages
    subscription_id = f'{STATUS_TOPIC}-test-{int(time.time())}'
    subscription_path = subscriber.subscription_path(PROJECT_ID, subscription_id)
    
    try:
        # Create temporary subscription
        print(f"\n[1/4] Creating temporary subscription: {subscription_id}")
        subscriber.create_subscription(
            request={
                "name": subscription_path,
                "topic": status_topic_path
            }
        )
        print("✅ Subscription created")
        
        # Publish PING directive
        print(f"\n[2/4] Publishing PING directive to {DIRECTIVES_TOPIC}")
        ping_message = {
            "action": "PING",
            "correlation_id": f"test-ping-{int(time.time())}",
            "timestamp": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        }
        
        future = publisher.publish(
            directives_topic_path,
            json.dumps(ping_message).encode('utf-8')
        )
        message_id = future.result()
        print(f"✅ PING published (message_id: {message_id})")
        
        # Subscribe and wait for STATUS response
        print(f"\n[3/4] Listening for STATUS response on {STATUS_TOPIC} (timeout: {TIMEOUT_SECONDS}s)")
        received_messages = []
        
        def callback(message):
            try:
                data = json.loads(message.data.decode('utf-8'))
                received_messages.append(data)
                print(f"✅ Received STATUS: {data.get('payload', {}).get('message', 'unknown')}")
                message.ack()
            except Exception as e:
                print(f"❌ Error processing message: {e}")
                message.nack()
        
        streaming_pull_future = subscriber.subscribe(subscription_path, callback=callback)
        
        # Wait for response
        start_time = time.time()
        while len(received_messages) == 0 and (time.time() - start_time) < TIMEOUT_SECONDS:
            time.sleep(0.5)
        
        streaming_pull_future.cancel()
        
        # Assert results
        print(f"\n[4/4] Asserting test results...")
        elapsed = time.time() - start_time
        
        if len(received_messages) > 0:
            status = received_messages[0]
            payload = status.get('payload', {})
            
            assert status.get('type') == 'STATUS', f"Expected STATUS, got {status.get('type')}"
            assert payload.get('message') == 'PONG_COMPLETE', f"Expected PONG_COMPLETE, got {payload.get('message')}"
            assert elapsed < TIMEOUT_SECONDS, f"Response took {elapsed}s, expected < {TIMEOUT_SECONDS}s"
            
            print("✅ All assertions passed!")
            print(f"   - Response time: {elapsed:.2f}s")
            print(f"   - Correlation ID: {status.get('correlation_id')}")
            print(f"   - Status message: {payload.get('message')}")
            return True
        else:
            print(f"❌ No STATUS message received within {TIMEOUT_SECONDS}s")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        # Cleanup: delete temporary subscription
        try:
            print(f"\n[Cleanup] Deleting temporary subscription: {subscription_id}")
            subscriber.delete_subscription(request={"subscription": subscription_path})
            print("✅ Subscription deleted")
        except Exception as e:
            print(f"⚠️  Failed to delete subscription: {e}")

if __name__ == '__main__':
    success = test_bus_loop()
    print("\n" + "=" * 80)
    if success:
        print("✅ TEST PASSED: Pub/Sub bus loop working correctly")
    else:
        print("❌ TEST FAILED: Pub/Sub bus loop not working")
    print("=" * 80)
    exit(0 if success else 1)

