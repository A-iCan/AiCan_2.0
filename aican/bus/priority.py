"""
Priority validation and semantic enforcement for AiCan bus messages.

Implements 3-tier priority system with SLO mapping and rate limiting.
Part of v3.1 schema refinements from architecture decision review.

Reference: /home/user/AiCan_2.0/docs/architecture/cg-architecture-decisions-v3.md
"""

from enum import IntEnum
from typing import Dict, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta


class PriorityTier(IntEnum):
    """Priority tier boundaries."""
    BACKGROUND_MIN = 0
    BACKGROUND_MAX = 3
    NORMAL_MIN = 4
    NORMAL_MAX = 6
    CRITICAL_MIN = 7
    CRITICAL_MAX = 9


@dataclass
class PrioritySLO:
    """Service Level Objective for a priority tier."""
    tier_name: str
    min_priority: int
    max_priority: int
    slo_ms: int  # P95 latency target in milliseconds
    can_preempt: list[str]  # Which tiers can be preempted


# Priority tier definitions with SLO mappings
PRIORITY_TIERS = {
    "background": PrioritySLO(
        tier_name="background",
        min_priority=PriorityTier.BACKGROUND_MIN,
        max_priority=PriorityTier.BACKGROUND_MAX,
        slo_ms=3600000,  # 1 hour
        can_preempt=[]
    ),
    "normal": PrioritySLO(
        tier_name="normal",
        min_priority=PriorityTier.NORMAL_MIN,
        max_priority=PriorityTier.NORMAL_MAX,
        slo_ms=5000,  # 5 seconds
        can_preempt=["background"]
    ),
    "critical": PrioritySLO(
        tier_name="critical",
        min_priority=PriorityTier.CRITICAL_MIN,
        max_priority=PriorityTier.CRITICAL_MAX,
        slo_ms=1000,  # 1 second
        can_preempt=["background", "normal"]
    )
}

# Default priority
DEFAULT_PRIORITY = 5  # Normal tier

# Critical priority rate limit (max % of total messages per day)
CRITICAL_PRIORITY_RATE_LIMIT_PCT = 5.0


def get_priority_tier(priority: int) -> Optional[str]:
    """
    Get the tier name for a given priority value.

    Args:
        priority: Priority value (0-9)

    Returns:
        Tier name ("background", "normal", "critical") or None if invalid
    """
    if not isinstance(priority, int) or priority < 0 or priority > 9:
        return None

    if PriorityTier.BACKGROUND_MIN <= priority <= PriorityTier.BACKGROUND_MAX:
        return "background"
    elif PriorityTier.NORMAL_MIN <= priority <= PriorityTier.NORMAL_MAX:
        return "normal"
    elif PriorityTier.CRITICAL_MIN <= priority <= PriorityTier.CRITICAL_MAX:
        return "critical"

    return None


def get_slo_ms(priority: int) -> Optional[int]:
    """
    Get the P95 latency SLO in milliseconds for a priority value.

    Args:
        priority: Priority value (0-9)

    Returns:
        SLO in milliseconds, or None if invalid priority
    """
    tier = get_priority_tier(priority)
    if not tier:
        return None
    return PRIORITY_TIERS[tier].slo_ms


def validate_priority(
    priority: int,
    meta: Optional[Dict] = None
) -> Tuple[bool, str]:
    """
    Validate priority value and check for required metadata.

    Priority 7-9 (critical) requires:
    - meta.escalation_reason: Why this is critical
    - meta.approved_by: Who approved (optional for automated systems)

    Args:
        priority: Priority value to validate
        meta: Message metadata dictionary

    Returns:
        Tuple of (is_valid: bool, error_message: str)
        If valid, error_message is empty string.
    """
    # Check priority range
    if not isinstance(priority, int):
        return False, f"Priority must be int, got {type(priority).__name__}"

    if priority < 0 or priority > 9:
        return False, f"Priority must be 0-9, got {priority}"

    # Check critical priority requirements
    if priority >= PriorityTier.CRITICAL_MIN:
        if not meta:
            return False, f"Priority {priority} requires metadata with escalation_reason"

        if "escalation_reason" not in meta:
            return False, f"Priority {priority} requires meta.escalation_reason field"

        escalation_reason = meta.get("escalation_reason")
        if not isinstance(escalation_reason, str) or not escalation_reason.strip():
            return False, "meta.escalation_reason must be non-empty string"

    return True, ""


def check_critical_priority_rate_limit(
    total_messages_today: int,
    critical_messages_today: int
) -> Tuple[bool, str]:
    """
    Check if critical priority (7-9) messages exceed rate limit.

    Critical messages should be <= 5% of total daily volume.
    If exceeded, new critical messages should be auto-downgraded to 6.

    Args:
        total_messages_today: Total message count for current day
        critical_messages_today: Critical priority message count for current day

    Returns:
        Tuple of (within_limit: bool, message: str)
    """
    if total_messages_today == 0:
        return True, ""

    critical_pct = (critical_messages_today / total_messages_today) * 100

    if critical_pct > CRITICAL_PRIORITY_RATE_LIMIT_PCT:
        return False, (
            f"Critical priority rate limit exceeded: "
            f"{critical_pct:.1f}% > {CRITICAL_PRIORITY_RATE_LIMIT_PCT}% "
            f"({critical_messages_today}/{total_messages_today} messages). "
            f"Auto-downgrading to priority 6."
        )

    return True, ""


def auto_downgrade_if_needed(
    priority: int,
    total_messages_today: int,
    critical_messages_today: int
) -> Tuple[int, str]:
    """
    Auto-downgrade critical priority if rate limit exceeded.

    Args:
        priority: Requested priority
        total_messages_today: Total message count for current day
        critical_messages_today: Critical priority message count for current day

    Returns:
        Tuple of (final_priority: int, reason: str)
        If not downgraded, reason is empty string.
    """
    if priority < PriorityTier.CRITICAL_MIN:
        return priority, ""

    within_limit, message = check_critical_priority_rate_limit(
        total_messages_today, critical_messages_today
    )

    if not within_limit:
        return 6, message  # Downgrade to max normal priority

    return priority, ""


def get_priority_description(priority: int) -> str:
    """
    Get human-readable description of priority level.

    Args:
        priority: Priority value (0-9)

    Returns:
        Description string
    """
    tier = get_priority_tier(priority)
    if not tier:
        return f"Invalid priority: {priority}"

    tier_info = PRIORITY_TIERS[tier]
    slo_desc = {
        "background": "< 1 hour",
        "normal": "< 5 seconds",
        "critical": "< 1 second"
    }[tier]

    use_cases = {
        "background": "Research, pattern mining, analytics",
        "normal": "Standard directives, status updates",
        "critical": "Production incidents, security alerts (requires justification)"
    }[tier]

    return (
        f"Priority {priority} ({tier.title()} tier): "
        f"P95 SLO {slo_desc}. "
        f"Use cases: {use_cases}."
    )


# Example usage and testing
if __name__ == "__main__":
    # Test cases
    test_cases = [
        # (priority, meta, should_be_valid, description)
        (5, None, True, "Normal priority without meta"),
        (3, None, True, "Background priority"),
        (8, None, False, "Critical priority without meta"),
        (8, {"escalation_reason": "Production outage"}, True, "Critical with reason"),
        (8, {"escalation_reason": ""}, False, "Critical with empty reason"),
        (10, None, False, "Out of range priority"),
        (-1, None, False, "Negative priority"),
        ("5", None, False, "Non-integer priority"),
    ]

    print("Priority Validation Tests:")
    print("-" * 80)

    for priority, meta, should_be_valid, description in test_cases:
        is_valid, error = validate_priority(priority, meta)
        status = "✅ PASS" if (is_valid == should_be_valid) else "❌ FAIL"

        print(f"{status} | {description}")
        print(f"     Priority: {priority}, Meta: {meta}")
        print(f"     Result: valid={is_valid}, error='{error}'")
        print()

    print("\nPriority Tier Information:")
    print("-" * 80)
    for p in range(10):
        print(get_priority_description(p))

    print("\nRate Limit Tests:")
    print("-" * 80)

    # Test rate limiting
    scenarios = [
        (100, 3, "Within limit"),
        (100, 6, "At limit"),
        (100, 10, "Exceeds limit"),
    ]

    for total, critical, desc in scenarios:
        within_limit, message = check_critical_priority_rate_limit(total, critical)
        pct = (critical / total) * 100
        status = "✅" if within_limit else "❌"
        print(f"{status} {desc}: {critical}/{total} ({pct:.1f}%)")
        if message:
            print(f"   {message}")
