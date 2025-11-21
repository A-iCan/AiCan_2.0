# ============================================================================
# DevAge/bus/bus_backlog_metrics.py
# ----------------------------------------------------------------------------
# P0: Bus backlog metrics + SLO enforcement
# - Computes basic queue health metrics for one or more coordination directories
# - Designed to be called from CI (GitHub Actions) and locally
# - Exits non-zero if configured SLOs are violated
# ----------------------------------------------------------------------------
# Usage (example):
#   python bus/bus_backlog_metrics.py \
#       bus/outbox bus/inbox \
#       --window-seconds 300 \
#       --log-file bus/backlog_metrics.log \
#       --max-age-slo-sec 300 \
#       --max-total-files 5000
#
# Notes:
# - This script is intentionally self-contained (no internal imports) so it can
#   be dropped into the repo with minimal wiring.
# - Default directories: bus/outbox (outgoing), bus/inbox (incoming)
# - CLI behavior is defensive: if you run it with *no* arguments, it prints
#   a clear usage hint instead of failing with argparse's SystemExit(2).
# ============================================================================

from __future__ import annotations

import argparse
import dataclasses
import os
import sys
import time
from pathlib import Path
from statistics import median
from typing import Iterable, List, Sequence


@dataclasses.dataclass
class BacklogMetrics:
    timestamp_utc: str
    directories: List[str]
    files_total: int
    files_recent_window: int
    window_seconds: int
    max_file_age_sec: float | None
    p50_file_age_sec: float | None
    p95_file_age_sec: float | None

    def to_log_line(self) -> str:
        parts = [
            f"timestamp_utc={self.timestamp_utc}",
            f"dirs={','.join(self.directories)}",
            f"files_total={self.files_total}",
            f"files_recent_window={self.files_recent_window}",
            f"window_seconds={self.window_seconds}",
            f"max_file_age_sec={self._fmt(self.max_file_age_sec)}",
            f"p50_file_age_sec={self._fmt(self.p50_file_age_sec)}",
            f"p95_file_age_sec={self._fmt(self.p95_file_age_sec)}",
        ]
        return " ".join(parts)

    @staticmethod
    def _fmt(value: float | None) -> str:
        return "na" if value is None else f"{value:.2f}"


def _iter_files(dirs: Sequence[Path]) -> Iterable[os.DirEntry]:
    for d in dirs:
        if not d.exists():
            sys.stderr.write(f"[WARN] backlog_metrics: directory does not exist: {d}\n")
            continue
        with os.scandir(d) as it:
            for entry in it:
                if not entry.is_file():
                    continue
                yield entry


def compute_metrics(dirs: Sequence[Path], window_seconds: int) -> BacklogMetrics:
    now = time.time()
    timestamp_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now))

    ages: List[float] = []
    files_recent = 0
    total = 0

    for entry in _iter_files(dirs):
        try:
            st = entry.stat(follow_symlinks=False)
        except FileNotFoundError:
            continue
        total += 1
        age = max(0.0, now - st.st_mtime)
        ages.append(age)
        if age <= window_seconds:
            files_recent += 1

    if not ages:
        metrics = BacklogMetrics(
            timestamp_utc=timestamp_utc,
            directories=[str(d) for d in dirs],
            files_total=0,
            files_recent_window=0,
            window_seconds=window_seconds,
            max_file_age_sec=None,
            p50_file_age_sec=None,
            p95_file_age_sec=None,
        )
        return metrics

    ages_sorted = sorted(ages)
    max_age = ages_sorted[-1]
    p50 = median(ages_sorted)
    idx_95 = max(0, int(0.95 * (len(ages_sorted) - 1)))
    p95 = ages_sorted[idx_95]

    return BacklogMetrics(
        timestamp_utc=timestamp_utc,
        directories=[str(d) for d in dirs],
        files_total=total,
        files_recent_window=files_recent,
        window_seconds=window_seconds,
        max_file_age_sec=max_age,
        p50_file_age_sec=p50,
        p95_file_age_sec=p95,
    )


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Compute backlog metrics for coordination bus directories and "
            "optionally enforce simple SLOs."
        )
    )
    parser.add_argument(
        "dirs",
        nargs="+",
        help=(
            "One or more directories to scan for coordination files. "
            "Default: bus/outbox (outgoing), bus/inbox (incoming)."
        ),
    )
    parser.add_argument(
        "--window-seconds",
        type=int,
        default=300,
        help="Window (in seconds) for files_recent_window metric (default: 300).",
    )
    parser.add_argument(
        "--log-file",
        type=str,
        default=None,
        help="Optional log file path to append a single metrics line to.",
    )
    parser.add_argument(
        "--max-age-slo-sec",
        type=float,
        default=None,
        help=(
            "If set, fail (exit 1) when max_file_age_sec exceeds this SLO. "
            "Treat as an upper bound on time-to-ACK."
        ),
    )
    parser.add_argument(
        "--max-total-files",
        type=int,
        default=None,
        help=(
            "If set, fail (exit 1) when files_total exceeds this threshold. "
            "Treat as a soft cap on queue depth."
        ),
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    if argv is None and len(sys.argv) <= 1:
        prog = Path(sys.argv[0]).name
        msg = (
            f"{prog}: no bus directories provided.\n"
            "Usage (example):\n"
            "  python bus/bus_backlog_metrics.py "
            "bus/outbox bus/inbox\n"
            "Or call from CI with BUS_DIRS wired in the workflow."
        )
        sys.stderr.write(msg + "\n")
        return 1

    args = parse_args(argv)
    dirs = [Path(d) for d in args.dirs]

    metrics = compute_metrics(dirs, window_seconds=args.window_seconds)

    line = metrics.to_log_line()
    print(line)

    if args.log_file:
        log_path = Path(args.log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        # Atomic write per SOP §5: tmp → move protocol
        tmp_path = Path(f"{log_path}.tmp.{os.getpid()}")
        try:
            with tmp_path.open("w", encoding="utf-8") as f:
                if log_path.exists():
                    # Read existing content and append
                    with log_path.open("r", encoding="utf-8") as existing:
                        f.write(existing.read())
                f.write(line + "\n")
            # Atomic move
            tmp_path.rename(log_path)
        except Exception as e:
            # Cleanup on failure
            if tmp_path.exists():
                tmp_path.unlink()
            sys.stderr.write(f"[ERROR] backlog_metrics: failed to write log file: {e}\n")

    violation = False

    if args.max_age_slo_sec is not None and metrics.max_file_age_sec is not None:
        if metrics.max_file_age_sec > args.max_age_slo_sec:
            sys.stderr.write(
                f"[ERROR] backlog_metrics: max_file_age_sec={metrics.max_file_age_sec:.2f} "
                f"exceeds SLO {args.max_age_slo_sec}\n"
            )
            violation = True

    if args.max_total_files is not None:
        if metrics.files_total > args.max_total_files:
            sys.stderr.write(
                f"[ERROR] backlog_metrics: files_total={metrics.files_total} "
                f"exceeds threshold {args.max_total_files}\n"
            )
            violation = True

    return 1 if violation else 0


def _test_compute_metrics_empty_tmpdir(tmp_path: Path) -> None:
    metrics = compute_metrics([tmp_path], window_seconds=60)
    assert metrics.files_total == 0
    assert metrics.files_recent_window == 0
    assert metrics.max_file_age_sec is None


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

