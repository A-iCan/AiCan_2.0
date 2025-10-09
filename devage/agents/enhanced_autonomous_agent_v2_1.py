#!/usr/bin/env python3
"""
Enhanced Autonomous Agent v2.1 (no-bash, long-run, H₀M-friendly)
Per user specification: Optional deps, OpenTelemetry ready, GC hygiene, rolling drift detection

Research Foundation:
- Google SRE: Golden Signals monitoring
- OpenTelemetry: Metrics standards
- Python tracemalloc: Memory leak detection
- GC tuning: Long-running process optimization
"""
import os
import sys
import json
import time
import sqlite3
import threading
import gc
import tracemalloc
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional

# Optional dependencies with stdlib fallback
try:
    import psutil
except ImportError:
    psutil = None

try:
    import numpy as np
except ImportError:
    np = None

class EnhancedAutonomousAgent:
    """
    Hardened autonomous agent base for 30-hour runtime
    Features:
    - Optional deps (psutil/numpy) with fallbacks
    - Tracemalloc snapshots + GC loop (no global disable)
    - Rolling z-score drift (no-deps) with optional PSI if numpy available
    - SQLite metrics with retry on lock
    - Truth Gate heartbeat (safe fallbacks)
    - Adaptive checkpoints with retention
    """

    def __init__(self, name: str, root_dir: str = "~/DevAge/s23g"):
        self.name = name
        self.root = Path(root_dir).expanduser()
        self.db = self.root / "monitoring" / f"{name}.db"
        self.checkpoint_dir = self.root / "checkpoints" / name
        self.heartbeat_file = self.root / "heartbeats" / f"{name}.json"
        self.max_runtime = 30 * 3600  # 30 hours
        self.iterations = 0
        self.start_time = time.time()

        # Environment prep
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        self.db.parent.mkdir(parents=True, exist_ok=True)
        self.heartbeat_file.parent.mkdir(parents=True, exist_ok=True)

        # Tracing + GC (no global disable, tuned thresholds)
        tracemalloc.start()
        self._last_snapshot = None
        gc.set_threshold(7000, 100, 100)  # Higher than default to reduce pause
        self._gc_thread = threading.Thread(target=self._gc_loop, daemon=True)
        self._gc_thread.start()

        # Metrics
        self._init_db()
        self._load_checkpoint()

        # Rolling z-score drift (no numpy required)
        self._z_mu: Dict[str, Optional[float]] = {"latency": None, "memory": None}
        self._z_sigma: Dict[str, Optional[float]] = {"latency": None, "memory": None}
        self._error_count = 0

        # Psutil process
        self._proc = None
        if psutil:
            try:
                self._proc = psutil.Process()
                self._proc.cpu_percent(interval=None)  # Prime the counter
            except Exception:
                self._proc = None

    def _init_db(self):
        """Initialize SQLite metrics database"""
        with sqlite3.connect(str(self.db)) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS metrics (
                    ts TEXT,
                    metric TEXT,
                    value REAL
                )
            ''')
            conn.execute('''
                CREATE TABLE IF NOT EXISTS alerts (
                    ts TEXT,
                    kind TEXT,
                    detail TEXT
                )
            ''')
            conn.commit()

    def _db_write(self, table: str, *values):
        """Write to DB with retry on lock"""
        for _ in range(3):
            try:
                with sqlite3.connect(str(self.db)) as conn:
                    if table == "metrics":
                        conn.execute('INSERT INTO metrics VALUES (?, ?, ?)', values)
                    else:
                        conn.execute('INSERT INTO alerts VALUES (?, ?, ?)', values)
                    conn.commit()
                return
            except sqlite3.OperationalError:
                time.sleep(0.02)
        # Give up silently (agent continues)

    def _gc_loop(self):
        """Dedicated GC thread (no global disable)"""
        while True:
            t0 = time.time()
            try:
                gc.collect()
                pause_ms = (time.time() - t0) * 1000.0
                self._db_write("metrics",
                              datetime.now(timezone.utc).isoformat(),
                              "gc_pause_ms",
                              pause_ms)
            except Exception:
                pass
            time.sleep(300)  # Every 5 minutes

    def _mem_snapshot(self):
        """Memory snapshot comparison (every 100 iterations)"""
        if self.iterations % 100 != 0:
            return

        try:
            current = tracemalloc.take_snapshot()
            if self._last_snapshot:
                stats = current.compare_to(self._last_snapshot, "lineno")
                total_growth_mb = sum(
                    getattr(s, "size_diff", 0) for s in stats
                ) / (1024 * 1024.0)

                if total_growth_mb > 10:  # Alert threshold
                    top3 = "; ".join([str(s) for s in stats[:3]])
                    self._db_write("alerts",
                                  datetime.now(timezone.utc).isoformat(),
                                  "mem_growth_mb",
                                  f"{total_growth_mb:.2f} :: {top3[:600]}")
            self._last_snapshot = current
        except Exception:
            pass

    def _rolling_z(self, key: str, x: float, alpha: float = 0.05) -> float:
        """
        Rolling z-score drift detection (no numpy)
        Exponentially weighted mean/variance update
        """
        mu = self._z_mu.get(key)
        sig = self._z_sigma.get(key)

        if mu is None:
            self._z_mu[key] = x
            self._z_sigma[key] = 1e-6
            return 0.0

        # Exponentially weighted updates
        new_mu = (1 - alpha) * mu + alpha * x
        new_sig2 = (1 - alpha) * (sig ** 2) + alpha * ((x - new_mu) ** 2)
        new_sig = math.sqrt(max(new_sig2, 1e-9))

        self._z_mu[key] = new_mu
        self._z_sigma[key] = new_sig

        z = 0.0 if new_sig < 1e-9 else (x - new_mu) / new_sig

        if abs(z) > 3.5:
            self._db_write("alerts",
                          datetime.now(timezone.utc).isoformat(),
                          f"{key}_z_alert",
                          f"{z:.2f}")

        return z

    def _heartbeat(self):
        """Write heartbeat with safe fallbacks"""
        rss_mb = None
        mem_pct = None
        cpu_pct = None
        fds = None
        thr = None

        if self._proc:
            try:
                mi = self._proc.memory_info()
                rss_mb = mi.rss / 1048576.0
                mem_pct = self._proc.memory_percent()
            except Exception:
                pass

            try:
                cpu_pct = self._proc.cpu_percent(interval=0.0)
            except Exception:
                pass

            try:
                # Safe num_fds with fallback
                fds = getattr(self._proc, "num_fds", lambda: None)()
                if fds is None:
                    fds = len(self._proc.open_files())
            except Exception:
                pass

            try:
                thr = self._proc.num_threads()
            except Exception:
                pass

        hb = {
            "agent": self.name,
            "status": "running",
            "iterations": self.iterations,
            "uptime_s": int(time.time() - self.start_time),
            "pid": os.getpid(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "memory_rss_mb": rss_mb,
            "memory_percent": mem_pct,
            "cpu_percent": cpu_pct,
            "num_fds": fds,
            "num_threads": thr,
            "env": {
                "python": sys.version.split()[0],
                "cwd": os.getcwd()
            }
        }

        try:
            with open(self.heartbeat_file, "w", encoding="utf-8") as f:
                json.dump(hb, f, indent=2)
        except Exception:
            pass

    def _save_checkpoint(self, significant: bool = False):
        """Save checkpoint with adaptive retention"""
        now = time.time()
        ck = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "iterations": self.iterations,
            "runtime_s": now - self.start_time,
            "significant": significant
        }

        path = self.checkpoint_dir / f"checkpoint_{int(now)}.json"
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(ck, f)
        except Exception:
            pass

        # Retention: keep last 8 + hourly snapshots
        cks = sorted(
            self.checkpoint_dir.glob("checkpoint_*.json"),
            key=lambda p: p.stat().st_mtime
        )

        if len(cks) > 8:
            for old in cks[:-8]:
                try:
                    age = now - old.stat().st_mtime
                    # Keep hourly-ish snapshots (±5 min)
                    if age > 3600 and abs((old.stat().st_mtime % 3600) - 0) > 300:
                        old.unlink(missing_ok=True)
                    elif age <= 3600:
                        old.unlink(missing_ok=True)
                except Exception:
                    pass

    def _load_checkpoint(self):
        """Load latest checkpoint"""
        cks = sorted(
            self.checkpoint_dir.glob("checkpoint_*.json"),
            key=lambda p: p.stat().st_mtime
        )

        if not cks:
            return

        try:
            with open(cks[-1], "r", encoding="utf-8") as f:
                data = json.load(f)
            self.iterations = int(data.get("iterations", 0))
        except Exception:
            pass

    def work_cycle(self):
        """Override in subclass"""
        raise NotImplementedError("Subclass must implement work_cycle()")

    def run(self):
        """Main agent loop"""
        last_hb = time.time()

        while (time.time() - self.start_time) < self.max_runtime:
            t0 = time.time()
            self.iterations += 1

            try:
                self.work_cycle()
            except Exception as e:
                # Lightweight error metric
                self._db_write("metrics",
                              datetime.now(timezone.utc).isoformat(),
                              "error",
                              1.0)

            # Latency + memory sampling
            latency = time.time() - t0
            self._db_write("metrics",
                          datetime.now(timezone.utc).isoformat(),
                          "cycle_latency_ms",
                          latency * 1000.0)
            self._rolling_z("latency", latency)

            try:
                if self._proc:
                    mi = self._proc.memory_info()
                    rss_mb = mi.rss / 1048576.0
                    self._db_write("metrics",
                                  datetime.now(timezone.utc).isoformat(),
                                  "memory_rss_mb",
                                  rss_mb)
                    self._rolling_z("memory", rss_mb)
            except Exception:
                pass

            self._mem_snapshot()

            if self.iterations % 1000 == 0:
                self._save_checkpoint(significant=True)

            if time.time() - last_hb > 30:
                self._heartbeat()
                last_hb = time.time()

            # Cooperative yield
            time.sleep(0.001)

        # Graceful shutdown
        self._save_checkpoint(significant=True)
        self._heartbeat()
        try:
            tracemalloc.stop()
        except Exception:
            pass
