#!/usr/bin/env python3
"""
Subscription-First Router (Zero-Touch)

Routes tasks to subscription-covered services first, with metered fallback only when needed.
Implements: Gemini Deep Think/Research, Jules for code, Claude for review.
"""

def route(task: dict):
    """
    Route task to appropriate subscription service.
    
    Args:
        task: Task dictionary with 'type' and 'priority' fields
        
    Returns:
        Routing decision dict with service and mode
    """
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


def route_with_capacity_check(task: dict, quotas: dict) -> dict:
    """
    Route with capacity checking (fail gracefully if quota exceeded).
    
    Args:
        task: Task dictionary
        quotas: Current quota state dict
        
    Returns:
        Routing decision with capacity status
    """
    base_route = route(task)
    service = base_route["service"]
    
    # Check capacity
    if service in quotas:
        if quotas[service]["remaining"] <= 0:
            # Fallback to metered API with budget warning
            return {
                "service": "fallback_api",
                "mode": "budget",
                "reason": f"{service} quota exceeded",
                "original_service": service
            }
    
    return base_route

