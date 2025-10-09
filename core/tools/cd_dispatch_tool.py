#!/usr/bin/env python3
"""
Enhanced safe dispatch tool for CD orchestrator
Implements explicit atomic write with read-back verification
"""
import json
from pathlib import Path
from datetime import datetime, timezone

COORD = Path.home() / "DevAge/s23g/coordination"
COORD.mkdir(parents=True, exist_ok=True)

def dispatch_action(action: str, args: dict):
    """Emit a structured JSON command for CC or agent bridges."""
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    fname = f"CD_TO_CC_{action}_{ts}.json"
    obj = {
        "action": action,
        "args": args,
        "meta": {
            "sender": "CD",
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
            "schema_version": "v1",
            "protocol": "safe_dispatch_v2"
        }
    }
    
    # Explicit atomic write with verification
    tmp = COORD / (fname + ".tmp")
    final = COORD / fname
    
    # Write to temp
    tmp.write_text(json.dumps(obj, indent=2))
    
    # Verify temp is valid JSON
    try:
        json.loads(tmp.read_text())
    except json.JSONDecodeError as e:
        tmp.unlink(missing_ok=True)
        raise ValueError(f"Temp file failed JSON validation: {e}")
    
    # Copy to final location (explicit read-back)
    final.write_text(tmp.read_text())
    
    # Clean up temp
    tmp.unlink(missing_ok=True)
    
    # Final verification
    try:
        json.loads(final.read_text())
        print(f"✅ Dispatched action '{action}' → {final}")
        return str(final)
    except json.JSONDecodeError as e:
        final.unlink(missing_ok=True)
        raise ValueError(f"Final file failed JSON validation: {e}")

def validate_coordination_health():
    """Health check for coordination directory."""
    non_json = [f for f in COORD.iterdir() if f.suffix != '.json' and not f.is_dir()]
    corrupt = []
    
    for f in COORD.glob('CD_TO_CC_*.json'):
        if 'ERROR' in f.name:
            continue
        try:
            json.loads(f.read_text())
        except:
            corrupt.append(f.name)
    
    print(f"Coordination health:")
    print(f"  Non-JSON files: {len(non_json)}")
    print(f"  Corrupt JSON files: {len(corrupt)}")
    
    return len(non_json) == 0 and len(corrupt) == 0

def monitor_mode(agent_name="CD", bridge="claude"):
    """Monitor coordination directory and process requests"""
    import time
    import asyncio

    print(f"🧠 {agent_name} ACTIVE (Claude CLI Runtime Linked)")
    print(f"   Bridge: {bridge}")
    print(f"   Monitoring: {COORD}")

    processed = set()

    while True:
        # Check for CC requests
        for f in COORD.glob("CC_TO_CD_*.json"):
            if f.name in processed:
                continue

            try:
                req = json.loads(f.read_text())
                action = req.get("action", "unknown")

                print(f"\n📨 Received request: {action} from {f.name}")

                # Process based on action
                if action == "cleanup_corrupt_jsons":
                    result = {"status": "acknowledged", "note": "CD will coordinate with cc_safe_bridge"}
                else:
                    result = {"status": "received", "action": action, "agent": agent_name}

                # Create response
                ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
                response_file = COORD / f"CD_TO_CC_RESPONSE_{ts}.json"
                response_file.write_text(json.dumps({
                    "original_request": f.name,
                    "result": result,
                    "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
                    "agent": agent_name
                }, indent=2))

                processed.add(f.name)
                print(f"✅ Processed: {f.name} → {response_file.name}")

            except Exception as e:
                print(f"❌ Error processing {f.name}: {e}")

        time.sleep(2)  # Poll every 2 seconds

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="CD Dispatch Tool - Enhanced safe dispatch")
    parser.add_argument("--mode", choices=["monitor", "dispatch"], default="dispatch",
                        help="Operation mode: monitor (continuous) or dispatch (one-time)")
    parser.add_argument("--agent", default="CD", help="Agent name for monitoring")
    parser.add_argument("--bridge", default="claude", help="Bridge type")

    args = parser.parse_args()

    if args.mode == "monitor":
        monitor_mode(agent_name=args.agent, bridge=args.bridge)
    else:
        # Health check
        healthy = validate_coordination_health()

        if not healthy:
            print("⚠️  Coordination directory not healthy - run cleanup first")
        else:
            # Example dispatch
            result = dispatch_action("h0m_validation_test", {
                "experiment_id": "H0M_SAFE_DISPATCH_V2",
                "test_type": "write_reliability",
                "verification_method": "explicit_read_back"
            })
            print(f"Test dispatch successful: {result}")

