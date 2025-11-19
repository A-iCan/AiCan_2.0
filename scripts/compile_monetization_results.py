#!/usr/bin/env python3
"""Compile monetization CSV logs into structured JSONL evidence for Guardrail 0."""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path("DevAge") / "monetization" / "_generated"
LOG_PATTERN = "monetization_log_*.csv"
OUTPUT_PATH = ROOT / "experiment_results.jsonl"


@dataclass
class MonetizationRow:
    ts: datetime
    experiment_id: str
    channel: str
    contacted: int
    responded: int
    calls: int
    deals: int
    time_spent_hours: float
    revenue_total: float


def _parse_int(row: Dict[str, str], key: str, default: int = 0) -> int:
    raw = (row.get(key) or "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid integer for {key}: {raw}") from exc


def _parse_float(row: Dict[str, str], key: str, default: float = 0.0) -> float:
    raw = (row.get(key) or "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid float for {key}: {raw}") from exc


def _parse_timestamp(value: Optional[str], fallback: datetime) -> datetime:
    raw = (value or "").strip()
    if not raw:
        return fallback
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        ts = datetime.fromisoformat(raw)
    except ValueError:
        return fallback
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return ts.astimezone(timezone.utc)


def load_rows() -> List[MonetizationRow]:
    if not ROOT.exists():
        raise SystemExit(f"[LOSS] Monetization directory missing: {ROOT}")

    csv_files = sorted(ROOT.glob(LOG_PATTERN))
    if not csv_files:
        raise SystemExit(
            f"[LOSS] No monetization CSV logs found under {ROOT} (pattern: {LOG_PATTERN})"
        )

    rows: List[MonetizationRow] = []
    for csv_path in csv_files:
        fallback_ts = datetime.fromtimestamp(csv_path.stat().st_mtime, tz=timezone.utc)
        with csv_path.open("r", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            for raw in reader:
                if not raw:
                    continue
                experiment_id = (raw.get("experiment_id") or raw.get("experiment") or "").strip()
                channel = (raw.get("channel") or "").strip()
                if not experiment_id:
                    raise ValueError(f"Missing experiment_id in {csv_path}")
                if not channel:
                    raise ValueError(f"Missing channel in {csv_path}")

                contacted = _parse_int(raw, "contacted")
                responded = _parse_int(raw, "responded")
                calls = _parse_int(raw, "calls")
                deals = _parse_int(raw, "deals")
                hours = _parse_float(raw, "time_spent_hours")
                revenue_total = _parse_float(raw, "revenue_total")
                ts = _parse_timestamp(raw.get("ts") or raw.get("timestamp"), fallback_ts)

                rows.append(
                    MonetizationRow(
                        ts=ts,
                        experiment_id=experiment_id,
                        channel=channel,
                        contacted=contacted,
                        responded=responded,
                        calls=calls,
                        deals=deals,
                        time_spent_hours=hours,
                        revenue_total=revenue_total,
                    )
                )

    if not rows:
        raise SystemExit("[LOSS] Monetization CSVs found but contained zero usable rows.")
    return rows


def row_to_entry(row: MonetizationRow) -> Dict[str, Any]:
    if row.contacted <= 0:
        raise ValueError(f"Row for experiment {row.experiment_id} has contacted={row.contacted}")

    response_rate = row.responded / row.contacted
    meeting_rate = row.calls / row.contacted
    deal_rate = row.deals / row.contacted
    revenue_per_contact = row.revenue_total / row.contacted if row.revenue_total else 0.0

    return {
        "ts": row.ts.isoformat().replace("+00:00", "Z"),
        "experiment_id": row.experiment_id,
        "channel": row.channel,
        "metrics": {
            "response_rate": response_rate,
            "meeting_rate": meeting_rate,
            "deal_rate": deal_rate,
            "revenue_per_contact": revenue_per_contact,
            "revenue_total": row.revenue_total,
        },
        "samples": {
            "contacted": row.contacted,
            "responded": row.responded,
            "calls": row.calls,
            "deals": row.deals,
            "time_spent_hours": row.time_spent_hours,
        },
    }


def compile_results() -> int:
    rows = load_rows()
    entries: List[Dict[str, Any]] = []

    for row in rows:
        try:
            entries.append(row_to_entry(row))
        except ValueError as exc:
            print(f"[LOSS] Skipping invalid row ({row.experiment_id}): {exc}")

    if not entries:
        raise SystemExit("[LOSS] All monetization rows invalid after filtering.")

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w", encoding="utf-8") as handle:
        for entry in entries:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")

    print(f"[OK ] Wrote {len(entries)} monetization entries to {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(compile_results())
