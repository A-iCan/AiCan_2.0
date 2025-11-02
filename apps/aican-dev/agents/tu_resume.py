#!/usr/bin/env python3
"""
Tu Resume - Resume paused orchestration with human approval/rejection
"""
import argparse
import sys
from tu_supervisor import TuSupervisor

def main():
    parser = argparse.ArgumentParser(description="Resume paused Tu orchestration")
    parser.add_argument("--thread", required=True, help="Thread ID to resume")
    parser.add_argument("--approve", action="store_true", help="Approve the deployment")
    parser.add_argument("--reject", action="store_true", help="Reject the deployment")
    
    args = parser.parse_args()
    
    if args.approve and args.reject:
        print("❌ Cannot both approve and reject")
        sys.exit(1)
    
    if not args.approve and not args.reject:
        print("❌ Must specify either --approve or --reject")
        sys.exit(1)
    
    supervisor = TuSupervisor()
    
    print(f"🔄 Resuming Tu orchestration: {args.thread}")
    print(f"🔐 Action: {'APPROVE' if args.approve else 'REJECT'}")
    print()
    
    state = supervisor.resume(args.thread, approved=args.approve)
    
    if state:
        print()
        print("🏁 Tu Resume Complete")
        print(f"📊 Final Status: {state.status}")
        if state.error:
            print(f"❌ Error: {state.error}")
        
        if state.status == "failed":
            sys.exit(1)
        else:
            sys.exit(0)
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()