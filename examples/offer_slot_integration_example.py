"""
Example: How to integrate Offer Slots into your application

This example demonstrates how to use the OfferSlotEngine in a real automation
success page to show targeted upgrade prompts.

Usage:
    python examples/offer_slot_integration_example.py
"""

from aican.monetization.offer_slots import OfferSlotEngine


def automation_success_handler(automation_id: str, user_id: str, user_plan: str, runs_count: int):
    """
    Example handler for automation success event.

    This would be called after an automation completes successfully.
    In a real app, this could be:
    - A Flask/FastAPI route handler
    - A background job processor
    - An event handler in your orchestrator

    Args:
        automation_id: ID of the automation that ran
        user_id: ID of the user who triggered it
        user_plan: User's current plan tier (free, pro, enterprise)
        runs_count: Total number of automation runs for this user
    """
    print(f"\n{'='*60}")
    print(f"🤖 Automation Success Handler")
    print(f"{'='*60}")
    print(f"Automation ID: {automation_id}")
    print(f"User ID: {user_id}")
    print(f"User Plan: {user_plan}")
    print(f"Total Runs: {runs_count}")
    print()

    # Initialize offer slot engine
    engine = OfferSlotEngine()

    # Evaluate if we should show an offer
    offer = engine.get_offer(
        slot_id="automation_run_success",
        event="automation_run_completed",
        context={
            "status": "success",
            "automation_id": automation_id,
            "user": {
                "id": user_id,
                "plan": user_plan,
                "automation_runs_count": runs_count
            }
        }
    )

    if offer:
        print("✅ Offer slot triggered!")
        print(f"\nSlot ID: {offer['slot_id']}")
        print(f"Variant ID: {offer['variant_id']}")
        print(f"Offer ID: {offer['offer_id']}")
        print(f"\nContent:")
        print(f"  Headline: {offer['content']['headline']}")
        print(f"  Body: {offer['content']['body']}")
        print(f"  CTA: {offer['content']['cta_text']} → {offer['content']['cta_url']}")
        print(f"  Dismiss: {offer['content'].get('dismiss_text', 'N/A')}")

        # Track impression
        engine.track_impression(
            slot_id=offer['slot_id'],
            variant_id=offer['variant_id'],
            user_id=user_id
        )

        # In a real app, you would return this offer to the frontend:
        # return {
        #     "automation_result": {...},
        #     "offer": offer
        # }

        print(f"\n💡 Next steps:")
        print(f"   1. User sees offer banner on automation result page")
        print(f"   2. If user clicks CTA: engine.track_click(...)")
        print(f"   3. If user dismisses: engine.track_dismiss(...)")
        print(f"   4. If user subscribes: engine.track_conversion(...)")
    else:
        print("❌ No offer to show")
        print("Reasons could be:")
        print("  - User is not on free/trial plan")
        print("  - User has not run enough automations (need 5+)")
        print("  - User hit max display limit")
        print("  - Cooldown period active")


def dashboard_onboarding_handler(user_id: str, user_plan: str, created_at: str):
    """
    Example handler for new user first login.

    Shows welcome modal with trial offer or discount.

    Args:
        user_id: ID of the user
        user_plan: User's plan (should be "free" for new users)
        created_at: ISO timestamp of user creation
    """
    print(f"\n{'='*60}")
    print(f"👋 Dashboard Onboarding Handler")
    print(f"{'='*60}")
    print(f"User ID: {user_id}")
    print(f"User Plan: {user_plan}")
    print(f"Created At: {created_at}")
    print()

    engine = OfferSlotEngine()

    offer = engine.get_offer(
        slot_id="dashboard_onboarding",
        event="user_first_login",
        context={
            "user": {
                "id": user_id,
                "plan": user_plan,
                "created_at": created_at
            }
        }
    )

    if offer:
        print("✅ Welcome modal triggered!")
        print(f"\nVariant: {offer['variant_id']}")
        print(f"Headline: {offer['content']['headline']}")
        print(f"Body: {offer['content']['body']}")
        print(f"CTA: {offer['content']['cta_text']}")

        engine.track_impression(
            slot_id=offer['slot_id'],
            variant_id=offer['variant_id'],
            user_id=user_id
        )

        print(f"\n🎯 This is an A/B test with 3 variants:")
        print(f"   - control: 14-day free trial")
        print(f"   - variant_a_discount: 20% off forever")
        print(f"   - variant_b_use_case: Personalized demo")
        print(f"\n   User got: {offer['variant_id']}")
    else:
        print("❌ No welcome offer (user might not be new)")


def usage_limit_warning_handler(user_id: str, user_plan: str, usage_percent: float):
    """
    Example handler for approaching usage limit.

    Shows banner when user hits 80% of free tier limit.

    Args:
        user_id: ID of the user
        user_plan: User's plan tier
        usage_percent: Percentage of limit used (0-100)
    """
    print(f"\n{'='*60}")
    print(f"⚠️  Usage Limit Warning Handler")
    print(f"{'='*60}")
    print(f"User ID: {user_id}")
    print(f"User Plan: {user_plan}")
    print(f"Usage: {usage_percent}% of limit")
    print()

    engine = OfferSlotEngine()

    offer = engine.get_offer(
        slot_id="free_tier_limit_approaching",
        event="usage_threshold_crossed",
        context={
            "user": {
                "id": user_id,
                "plan": user_plan
            },
            "usage": {
                "percent_of_limit": usage_percent
            }
        }
    )

    if offer:
        print("✅ Usage warning banner triggered!")
        print(f"\nHeadline: {offer['content']['headline']}")
        print(f"Body: {offer['content']['body']}")
        print(f"CTA: {offer['content']['cta_text']}")

        engine.track_impression(
            slot_id=offer['slot_id'],
            variant_id=offer['variant_id'],
            user_id=user_id
        )

        print(f"\n📊 This creates urgency: upgrade before hitting hard limit")
    else:
        print("❌ No usage warning (threshold not reached or not free plan)")


def simulate_conversion(user_id: str, slot_id: str, variant_id: str, plan: str):
    """
    Simulate a user converting after seeing an offer.

    In real app, this would be called when subscription is created.

    Args:
        user_id: ID of the user who converted
        slot_id: Which offer slot led to conversion
        variant_id: Which variant was shown
        plan: Plan tier user subscribed to
    """
    print(f"\n{'='*60}")
    print(f"💰 Conversion Event")
    print(f"{'='*60}")

    engine = OfferSlotEngine()

    # Map plan to revenue
    revenue_map = {
        "starter": 29.0,
        "pro": 99.0,
        "enterprise": 499.0
    }
    revenue = revenue_map.get(plan, 0.0)

    engine.track_conversion(
        slot_id=slot_id,
        variant_id=variant_id,
        user_id=user_id,
        revenue=revenue,
        conversion_event="subscription_created"
    )

    print(f"User {user_id} subscribed to {plan} (${revenue}/mo)")
    print(f"Attribution: slot={slot_id}, variant={variant_id}")
    print(f"\n✅ This conversion will be counted in analytics!")


def main():
    """Run example scenarios."""
    print("\n" + "="*60)
    print("OFFER SLOTS FRAMEWORK - INTEGRATION EXAMPLES")
    print("="*60)

    # Scenario 1: Automation success (free user with 6 runs)
    # Expected: Show upgrade offer (condition: runs > 5)
    automation_success_handler(
        automation_id="auto_123",
        user_id="user_alice",
        user_plan="free",
        runs_count=6
    )

    # Scenario 2: Automation success (free user with only 2 runs)
    # Expected: No offer (condition not met: runs > 5)
    automation_success_handler(
        automation_id="auto_456",
        user_id="user_bob",
        user_plan="free",
        runs_count=2
    )

    # Scenario 3: New user first login
    # Expected: Show welcome modal (A/B test)
    from datetime import datetime, timedelta
    new_user_created = (datetime.now() - timedelta(hours=1)).isoformat()

    dashboard_onboarding_handler(
        user_id="user_charlie",
        user_plan="free",
        created_at=new_user_created
    )

    # Scenario 4: Usage limit approaching
    # Expected: Show warning banner
    usage_limit_warning_handler(
        user_id="user_diana",
        user_plan="free",
        usage_percent=85.0
    )

    # Scenario 5: Simulate conversion
    # Expected: Track revenue attribution
    simulate_conversion(
        user_id="user_alice",
        slot_id="automation_run_success",
        variant_id="control",
        plan="pro"
    )

    print("\n" + "="*60)
    print("✅ Examples complete!")
    print("="*60)
    print("\nNext steps:")
    print("1. Wire these handlers into your actual app routes")
    print("2. Connect analytics tracking to PostHog/Mixpanel")
    print("3. Implement frontend components (OfferBanner, OfferModal)")
    print("4. Run A/B tests and measure conversion rates")
    print("5. Iterate on copy and targeting rules\n")


if __name__ == "__main__":
    main()
