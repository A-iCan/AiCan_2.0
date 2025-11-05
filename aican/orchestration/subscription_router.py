#!/usr/bin/env python3
def route(task: dict):
    t = task.get("type","default")
    # Think & Research → Gemini subscription modes
    if t in ("strategy","research","multimodal","long_context"):
        return {"service":"gemini","mode":("deep_research" if t=="research" else "deep_think")}
    # Code ops → Jules (subscription)
    if t in ("code","tests","docs","pr"):
        return {"service":"jules","mode":"autonomous"}
    # Review/gates → Claude (subscription surface), escalate only on P0
    if t in ("review","gate"):
        return {"service":"claude","mode":("opus_emergency" if task.get("priority")=="P0" else "sonnet_review")}
    return {"service":"fallback_api","mode":"budget"}
