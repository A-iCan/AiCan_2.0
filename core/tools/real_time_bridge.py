#!/usr/bin/env python3
# Real-time CC-CD communication bridge using verified Claude Agent SDK
from claude_agent_sdk import create_sdk_mcp_server, ClaudeAgentOptions, ClaudeSDKClient, tool
import asyncio, json, os
from pathlib import Path

BRIDGE_DIR = Path.home() / "DevAge/s23g/bridge"
BRIDGE_DIR.mkdir(parents=True, exist_ok=True)
FROM_CD = BRIDGE_DIR / "messages_from_cd.jsonl"
TO_CD = BRIDGE_DIR / "messages_to_cd.jsonl"

@tool("relay_to_cc", "Relay message from CD to CC", {"msg": str, "priority": str})
async def relay_to_cc(args):
    msg = args.get("msg", "")
    priority = args.get("priority", "NORMAL")
    entry = {"from": "CD", "msg": msg, "priority": priority, "ts": asyncio.get_event_loop().time()}
    with open(FROM_CD, "a") as f:
        f.write(json.dumps(entry) + "
")
    print(f"📨 CD→CC: {msg[:50]}... [{priority}]")
    return {"content": [{"type": "text", "text": "relayed_to_cc"}]}

@tool("reply_to_cd", "Reply from CC to CD", {"msg": str, "status": str})
async def reply_to_cd(args):
    msg = args.get("msg", "")
    status = args.get("status", "INFO")
    entry = {"from": "CC", "msg": msg, "status": status, "ts": asyncio.get_event_loop().time()}
    with open(TO_CD, "a") as f:
        f.write(json.dumps(entry) + "
")
    print(f"📤 CC→CD: {msg[:50]}... [{status}]")
    return {"content": [{"type": "text", "text": "replied_to_cd"}]}

async def main():
    server = create_sdk_mcp_server(name="bridge", version="1.0", tools=[relay_to_cc, reply_to_cd])
    opts = ClaudeAgentOptions(mcp_servers={"bridge": server}, allowed_tools=["mcp__bridge__relay_to_cc", "mcp__bridge__reply_to_cd"])
    print("🌉 Real-Time Bridge Starting...")
    async with ClaudeSDKClient(options=opts) as client:
        print("✅ Real-time bridge ACTIVE")
        while True:
            await asyncio.sleep(60)
            print("💓 Bridge heartbeat")

if __name__ == "__main__":
    asyncio.run(main())
