import argparse, os
from tu_graph import app, TuState
parser = argparse.ArgumentParser()
parser.add_argument("--goal", required=True)
parser.add_argument("--auto-approve", action="store_true")
args = parser.parse_args()
# If auto-approve: skip any gates (we wired security->deploy directly in this version)
state = TuState(goal=args.goal, require_human_approval=(not args.auto_approve))
thread = {"configurable": {"thread_id": "tu-"+str(abs(hash(args.goal))) }}
print(f"▶️ Tu start: {args.goal} (auto={args.auto_approve})")
for update in app.stream(state, thread, stream_mode="updates"):
    for node, val in update.items():
        if node == "checkpoint": continue
        print(f"[{node}] {getattr(val,'status','')}{' ❌ '+getattr(val,'error','') if getattr(val,'status','')=='failed' else ''}")
print("✅ Tu done")
