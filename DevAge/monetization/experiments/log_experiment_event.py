#!/usr/bin/env python3
"""
Simple, append-only experiment logger for MergeProof & monetization.

- Pure stdlib (csv, json, datetime)
- One script, three experiment types:
  - internal_ci
  - pilot_customer
  - outbound_funnel

Usage:
  python log_experiment_event.py internal_ci --file path/to.csv key=value ...
"""

import argparse
import csv
import os
import sys
from datetime import datetime
from typing import Dict, List

ISO_FORMATS = [
    "%Y-%m-%dT%H:%M:%SZ",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d",
]


def parse_iso_dt(value: str):
    for fmt in ISO_FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"Could not parse datetime: {value!r}")


SCHEMAS: Dict[str, List[str]] = {
    "internal_ci": [
        "timestamp_utc",
        "repo",
        "pr_number",
        "branch",
        "arm",  # control | mergeproof | mergeproof+gate
        "author",
        "created_at",
        "first_review_started_at",
        "first_approval_at",
        "merged_at",
        "review_duration_hours",
        "queue_duration_hours",
        "merge_duration_hours",
        "comment_count",
        "change_request_count",
        "lines_added",
        "lines_deleted",
        "incident_within_14d",
        "incident_type",
        "incident_notes",
        "mergeproof_used",
        "mergeproof_version",
        "gate_status",
        "notes",
    ],
    "pilot_customer": [
        "timestamp_utc",
        "customer_id",
        "company_name",
        "contact_name",
        "contact_email",
        "segment",
        "source",
        "trial_plan",
        "trial_start_date",
        "trial_end_date",
        "seats_committed",
        "sdk_used",
        "api_calls_total",
        "projects_onboarded",
        "decision_outcome",
        "acv_usd",
        "reason_lost",
        "will_revisit_in_months",
        "notes",
    ],
    "outbound_funnel": [
        "timestamp_utc",
        "campaign_id",
        "prospect_id",
        "company_name",
        "contact_name",
        "contact_email_or_handle",
        "channel",
        "touch_number",
        "template_id",
        "subject_or_hook",
        "call_to_action",
        "response_type",
        "meeting_booked",
        "meeting_date",
        "deal_stage",
        "deal_size_estimate_usd",
        "actual_deal_size_usd",
        "outcome_notes",
    ],
}


def ensure_headers(path: str, fieldnames: List[str]) -> None:
    """Create file with headers if missing. Fail if existing header mismatches."""
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
        return

    # Validate header
    with open(path, "r", newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        try:
            header = next(reader)
        except StopIteration:
            # empty file
            with open(path, "w", newline="", encoding="utf-8") as wf:
                writer = csv.DictWriter(wf, fieldnames=fieldnames)
                writer.writeheader()
            return

    if header != fieldnames:
        raise RuntimeError(
            f"Existing header mismatch in {path}.\n"
            f"Expected: {fieldnames}\n"
            f"Found:    {header}"
        )


def parse_kv_args(kv_list: List[str]) -> Dict[str, str]:
    data: Dict[str, str] = {}
    for item in kv_list:
        if "=" not in item:
            raise ValueError(f"Invalid key=value pair: {item!r}")
        key, value = item.split("=", 1)
        data[key.strip()] = value.strip()
    return data


def coerce_bool(value: str) -> str:
    if value == "":
        return ""
    v = value.strip().lower()
    if v in ("true", "1", "yes", "y"):
        return "true"
    if v in ("false", "0", "no", "n"):
        return "false"
    raise ValueError(f"Cannot interpret {value!r} as bool")


def compute_internal_ci_durations(row: Dict[str, str]) -> None:
    """Fill duration fields if timestamps are present."""
    try:
        created = parse_iso_dt(row["created_at"])
        first_review = parse_iso_dt(row["first_review_started_at"])
        first_approval = parse_iso_dt(row["first_approval_at"])
        merged = parse_iso_dt(row["merged_at"])
    except Exception:
        # If any timestamp missing or unparsable, leave durations blank
        row["review_duration_hours"] = ""
        row["queue_duration_hours"] = ""
        row["merge_duration_hours"] = ""
        return

    def hours(a: datetime, b: datetime) -> str:
        return f"{(b - a).total_seconds() / 3600.0:.3f}"

    row["queue_duration_hours"] = hours(created, first_review)
    row["review_duration_hours"] = hours(first_review, first_approval)
    row["merge_duration_hours"] = hours(first_approval, merged)


def normalize_row(experiment: str, raw: Dict[str, str]) -> Dict[str, str]:
    schema = SCHEMAS[experiment]
    row: Dict[str, str] = {field: "" for field in schema}

    # Always set timestamp_utc now
    from datetime import timezone
    row["timestamp_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Copy known fields
    for key, value in raw.items():
        if key not in schema:
            raise ValueError(
                f"Unknown field {key!r} for experiment {experiment!r}. "
                f"Allowed fields: {schema}"
            )
        row[key] = value

    # Coerce booleans / numeric where critical; keep everything as string in CSV.
    if experiment == "internal_ci":
        for bfield in ("incident_within_14d", "mergeproof_used"):
            if row[bfield] != "":
                row[bfield] = coerce_bool(row[bfield])

        for nfield in ("comment_count", "change_request_count", "lines_added", "lines_deleted"):
            if row[nfield] != "":
                try:
                    int(row[nfield])
                except ValueError:
                    raise ValueError(f"{nfield} must be an integer, got {row[nfield]!r}")

        compute_internal_ci_durations(row)

    elif experiment == "pilot_customer":
        for bfield in ("sdk_used",):
            if row[bfield] != "":
                row[bfield] = coerce_bool(row[bfield])
        for nfield in ("seats_committed", "api_calls_total", "projects_onboarded", "acv_usd", "will_revisit_in_months"):
            if row[nfield] != "":
                try:
                    float(row[nfield])
                except ValueError:
                    raise ValueError(f"{nfield} must be numeric, got {row[nfield]!r}")

    elif experiment == "outbound_funnel":
        for bfield in ("meeting_booked",):
            if row[bfield] != "":
                row[bfield] = coerce_bool(row[bfield])
        for nfield in ("touch_number", "deal_size_estimate_usd", "actual_deal_size_usd"):
            if row[nfield] != "":
                try:
                    float(row[nfield])
                except ValueError:
                    raise ValueError(f"{nfield} must be numeric, got {row[nfield]!r}")

    return row


def main() -> None:
    parser = argparse.ArgumentParser(description="Log a single experiment event row.")
    parser.add_argument(
        "experiment",
        choices=SCHEMAS.keys(),
        help="Experiment type: internal_ci | pilot_customer | outbound_funnel",
    )
    parser.add_argument(
        "--file",
        required=True,
        help="Path to CSV file (created if missing).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Read a JSON object from stdin instead of key=value pairs.",
    )
    parser.add_argument(
        "kv",
        nargs="*",
        help="key=value pairs if not using --json.",
    )

    args = parser.parse_args()

    if args.json:
        try:
            import json

            raw = json.load(sys.stdin)
            if not isinstance(raw, dict):
                raise ValueError("JSON input must be an object mapping field->value.")
            raw_data = {str(k): "" if v is None else str(v) for k, v in raw.items()}
        except Exception as e:
            raise SystemExit(f"Failed to parse JSON from stdin: {e}")
    else:
        try:
            raw_data = parse_kv_args(args.kv)
        except Exception as e:
            raise SystemExit(str(e))

    if "timestamp_utc" in raw_data:
        # Ignore manual timestamp_utc; we always set current time
        raw_data.pop("timestamp_utc")

    try:
        row = normalize_row(args.experiment, raw_data)
    except Exception as e:
        raise SystemExit(f"Error normalizing row: {e}")

    fieldnames = SCHEMAS[args.experiment]
    try:
        ensure_headers(args.file, fieldnames)
    except Exception as e:
        raise SystemExit(f"Header error: {e}")

    with open(args.file, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writerow(row)

    print(f"Logged {args.experiment} event to {args.file}")


if __name__ == "__main__":
    main()

