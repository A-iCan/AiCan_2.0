#!/usr/bin/env python3
"""
Stripe Usage Event Emitter

Emits usage events to Stripe for usage-based monetization.
Uses test mode for initial deployment.

Usage:
    python scripts/usage_events.py --event-type directive_accepted
    python scripts/usage_events.py --event-type pr_created --quantity 1 --customer-id cus_xxx

Correlation: zero-relay-comms-20251026
SOP: v14.0
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from typing import Dict, Any, Optional

try:
    import requests
except ImportError:
    print("Error: requests not installed. Run: pip install requests", file=sys.stderr)
    sys.exit(1)


# Configuration
STRIPE_TEST_KEY = os.getenv('STRIPE_TEST_KEY', '')
STRIPE_API_BASE = 'https://api.stripe.com/v1'

# Event type to meter event mapping
EVENT_METERS = {
    'directive_accepted': {
        'meter_name': 'agent_directives',
        'display_name': 'Agent Directives Processed',
        'quantity': 1
    },
    'pr_created': {
        'meter_name': 'pull_requests',
        'display_name': 'Pull Requests Created',
        'quantity': 1
    },
    'pr_merged': {
        'meter_name': 'pull_requests_merged',
        'display_name': 'Pull Requests Merged',
        'quantity': 1
    },
    'computation_hour': {
        'meter_name': 'computation_hours',
        'display_name': 'Computation Hours',
        'quantity': 1
    }
}


def emit_usage_event(
    event_type: str,
    customer_id: Optional[str] = None,
    quantity: int = 1,
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Emit a usage event to Stripe.
    
    Args:
        event_type: Type of event (directive_accepted, pr_created, etc.)
        customer_id: Stripe customer ID (optional for test mode)
        quantity: Quantity of usage (default: 1)
        metadata: Additional metadata to attach to event
    
    Returns:
        API response dict
    """
    if not STRIPE_TEST_KEY:
        print("Warning: STRIPE_TEST_KEY not set, skipping usage event", file=sys.stderr)
        return {'status': 'skipped', 'reason': 'no_stripe_key'}
    
    if event_type not in EVENT_METERS:
        print(f"Error: Unknown event type: {event_type}", file=sys.stderr)
        print(f"Valid types: {', '.join(EVENT_METERS.keys())}", file=sys.stderr)
        sys.exit(1)
    
    meter_config = EVENT_METERS[event_type]
    
    # Prepare event data
    event_data = {
        'event_name': meter_config['meter_name'],
        'payload': {
            'value': str(quantity),
            'stripe_customer_id': customer_id or 'test_customer',
        }
    }
    
    # Add metadata
    if metadata:
        event_data['payload']['metadata'] = metadata
    
    # Add timestamp
    timestamp = int(time.time())
    event_data['payload']['timestamp'] = timestamp
    
    # For test mode, we'll use the Billing Meter Events API
    # https://stripe.com/docs/api/billing/meter-event
    headers = {
        'Authorization': f'Bearer {STRIPE_TEST_KEY}',
        'Content-Type': 'application/x-www-form-urlencoded'
    }
    
    # Prepare form data
    form_data = {
        'event_name': event_data['event_name'],
        'timestamp': timestamp,
    }
    
    # Add nested payload fields
    for key, value in event_data['payload'].items():
        if isinstance(value, dict):
            for nested_key, nested_value in value.items():
                form_data[f'payload[{key}][{nested_key}]'] = nested_value
        else:
            form_data[f'payload[{key}]'] = value
    
    try:
        # Emit to Stripe Billing Meter Events API
        response = requests.post(
            f'{STRIPE_API_BASE}/billing/meter_events',
            headers=headers,
            data=form_data
        )
        
        if response.status_code in [200, 201]:
            print(f"✅ Usage event emitted: {event_type} (quantity: {quantity})", file=sys.stderr)
            return response.json()
        else:
            # For test mode, log error but don't fail
            print(f"Warning: Stripe API returned {response.status_code}", file=sys.stderr)
            print(f"Response: {response.text}", file=sys.stderr)
            return {
                'status': 'error',
                'code': response.status_code,
                'message': response.text
            }
    
    except Exception as e:
        print(f"Warning: Failed to emit usage event: {e}", file=sys.stderr)
        return {'status': 'error', 'message': str(e)}


def load_directive_payload() -> Optional[Dict[str, Any]]:
    """Load directive payload from environment."""
    payload_json = os.getenv('DIRECTIVE_PAYLOAD', '')
    if not payload_json:
        return None
    
    try:
        return json.loads(payload_json)
    except json.JSONDecodeError:
        return None


def extract_metadata_from_directive(directive: Dict[str, Any]) -> Dict[str, str]:
    """Extract relevant metadata from directive for usage event."""
    metadata = {}
    
    if 'correlation_id' in directive:
        metadata['correlation_id'] = directive['correlation_id']
    
    if 'agent_id' in directive:
        metadata['agent_id'] = directive['agent_id']
    
    actual_directive = directive.get('directive', directive)
    if 'branch_name' in actual_directive:
        metadata['branch_name'] = actual_directive['branch_name']
    
    return metadata


def main():
    parser = argparse.ArgumentParser(
        description='Emit usage events to Stripe for AiCan monetization',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Emit directive accepted event
  python scripts/usage_events.py --event-type directive_accepted

  # Emit PR created event with customer ID
  python scripts/usage_events.py --event-type pr_created --customer-id cus_xxx

  # Emit computation hour event with quantity
  python scripts/usage_events.py --event-type computation_hour --quantity 2.5

Supported event types:
  - directive_accepted: Agent directive processed
  - pr_created: Pull request created by agent
  - pr_merged: Pull request merged
  - computation_hour: Agent computation time
        """
    )
    
    parser.add_argument(
        '--event-type',
        required=True,
        choices=list(EVENT_METERS.keys()),
        help='Type of usage event to emit'
    )
    
    parser.add_argument(
        '--customer-id',
        help='Stripe customer ID (optional, uses test customer if not provided)'
    )
    
    parser.add_argument(
        '--quantity',
        type=float,
        default=1.0,
        help='Quantity of usage (default: 1)'
    )
    
    parser.add_argument(
        '--metadata-json',
        help='Additional metadata as JSON string'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Print event without emitting to Stripe'
    )
    
    args = parser.parse_args()
    
    # Load directive payload from environment if available
    directive = load_directive_payload()
    metadata = extract_metadata_from_directive(directive) if directive else {}
    
    # Add custom metadata if provided
    if args.metadata_json:
        try:
            custom_metadata = json.loads(args.metadata_json)
            metadata.update(custom_metadata)
        except json.JSONDecodeError as e:
            print(f"Error: Invalid metadata JSON: {e}", file=sys.stderr)
            sys.exit(1)
    
    # Dry run: just print
    if args.dry_run:
        event_preview = {
            'event_type': args.event_type,
            'meter': EVENT_METERS[args.event_type]['meter_name'],
            'quantity': args.quantity,
            'customer_id': args.customer_id or 'test_customer',
            'metadata': metadata,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        print("DRY RUN - Would emit:", file=sys.stderr)
        print(json.dumps(event_preview, indent=2))
        return
    
    # Emit event
    result = emit_usage_event(
        event_type=args.event_type,
        customer_id=args.customer_id,
        quantity=int(args.quantity),
        metadata=metadata if metadata else None
    )
    
    # Output result
    print(json.dumps(result, indent=2))
    
    # Exit with error code if emission failed
    if result.get('status') == 'error':
        sys.exit(1)


if __name__ == '__main__':
    main()
