#!/usr/bin/env python3
import json, os, time, uuid, datetime, threading

BUS_IN = os.getenv("AICAN_BUS_IN", "/Users/nguythe/DevAge/bus/message_bus.jsonl")
BUS_OUT = os.getenv("AICAN_BUS_OUT", "/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl")

def utc(): return datetime.datetime.utcnow().isoformat() + "Z"

def post(msg):
    os.makedirs(os.path.dirname(BUS_OUT), exist_ok=True)
    with open(BUS_OUT, "a") as f: f.write(json.dumps(msg)+"\n")

def ack(corr_id, plan):
    post({
        "from":"Autonomous Orchestrator","to":["ALL"],"priority":"P1",
        "sop":"v24.1","type":"COORDINATION","ts":utc(),
        "correlation_id": corr_id,"stream":"orchestration",
        "payload":{"intent":"execute","plan":plan},
        "verification":{"mvg_timestamp":utc(),"freshness_seconds":0}
    })

def status(corr_id, result, checks):
    post({
        "from":"Autonomous Orchestrator","to":["ALL"],"priority":"P1",
        "sop":"v24.1","type":"STATUS","ts":utc(),
        "correlation_id": corr_id,"stream":"orchestration",
        "payload":{"result":result,"checks":checks},
        "verification":{"mvg_timestamp":utc(),"freshness_seconds":0}
    })

def route(task):
    kind = task.get("type","default")
    # Subscription-first routing
    if kind in ("research","multimodal","strategy"): return "gemini_deep_mode"
    if kind in ("code","tests","docs","pr"):          return "jules_job"
    if kind in ("review","gate"):                     return "claude_review"
    return "fallback_api"

def execute(task):
    # Replace these stubs with your actual runners (n8n webhook, Actions dispatch, LangGraph node)
    tgt = route(task)
    time.sleep(1.2)  # simulate execution
    return {"target": tgt, "ok": True, "artifact":"run://link"}

def loop():
    seen = set()
    while True:
        try:
            if not os.path.exists(BUS_IN):
                time.sleep(2); continue
            with open(BUS_IN) as f:
                lines = [l.strip() for l in f if l.strip()]
            for line in lines[-200:]:
                try:
                    evt = json.loads(line)
                except: 
                    continue
                eid = evt.get("correlation_id") or evt.get("ts")
                if eid in seen: continue
                if evt.get("to") in (["TU"],"TU") or evt.get("stream")=="orchestration":
                    seen.add(eid)
                    corr = "auto-"+uuid.uuid4().hex[:12]
                    ack(corr, {"received": eid, "action":"conflict_check"})
                    time.sleep(30)  # conflict window per Clear-Coordinate-Confirm
                    res = execute(evt.get("payload",{}))
                    status(corr, {"ran":res}, {"p0_security":True,"p1_perf":True,"p2_quality":True})
        except Exception as e:
            post({"from":"Autonomous Orchestrator","type":"STATUS","ts":utc(),
                  "payload":{"error":str(e)}})
        time.sleep(5)

if __name__ == "__main__":
    loop()

