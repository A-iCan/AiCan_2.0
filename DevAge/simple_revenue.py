#!/usr/bin/env python3
from aican.monetization.offer_slots import OfferSlotEngine
import json
import argparse
import sys


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate an offer using OfferSlotEngine.")
    parser.add_argument("--customer-id", default="customer_001", help="Customer identifier")
    parser.add_argument("--slot-type", default="standard", help="Slot type (e.g., standard, premium)")
    parser.add_argument(
        "--out",
        default="",
        help="Optional path to write JSON output. If empty, prints to stdout.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    engine = OfferSlotEngine()
    # generate_offer_for_customer supports customer_id; slot_type is used by generate_offer_for_slot
    # Prefer slot-specific method if available on engine, otherwise fallback.
    try:
        if hasattr(engine, "generate_offer_for_slot"):
            offer = engine.generate_offer_for_slot(args.customer_id, args.slot_type)  # type: ignore[attr-defined]
        else:
            offer = engine.generate_offer_for_customer(args.customer_id)
    except Exception as exc:
        sys.stderr.write(f"error: failed to generate offer: {exc}\n")
        return 1

    payload = json.dumps(offer, indent=2)
    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(payload)
        except Exception as exc:
            sys.stderr.write(f"error: failed to write output file {args.out}: {exc}\n")
            return 1
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


