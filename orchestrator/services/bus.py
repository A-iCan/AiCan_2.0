from pathlib import Path
import json
import os
import fcntl
from datetime import datetime

BUS_DIR = Path("/Users/nguythe/DevAge/bus")
BUS_DIR.mkdir(parents=True, exist_ok=True)
CUR = BUS_DIR / "message_bus.current"
LOG = BUS_DIR / "message_bus.log"

CUR.touch(exist_ok=True)

_DEF = {"required": ["source", "event", "ts"]}


def _with_lock(fp):
    fcntl.flock(fp.fileno(), fcntl.LOCK_EX)


def append_task(record: dict):
    for k in _DEF["required"]:
        if k not in record:
            raise ValueError(f"missing field {k}")
    line = json.dumps(record, ensure_ascii=False)
    with open(CUR, "a") as fp:
        _with_lock(fp)
        fp.write(line + "\n")


def rotate_bus():
    ts = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    new_file = BUS_DIR / f"message_bus.{ts}.jsonl"
    new_file.touch()
    with open(BUS_DIR / "bus.lock", "w") as lock:
        _with_lock(lock)
        tmp = BUS_DIR / "message_bus.next"
        if tmp.exists():
            tmp.unlink()
        os.symlink(new_file.name, tmp)
        os.replace(tmp, CUR)  # atomic switch
    with open(LOG, "a") as lf:
        lf.write(f"rotated to {new_file.name}\n")

