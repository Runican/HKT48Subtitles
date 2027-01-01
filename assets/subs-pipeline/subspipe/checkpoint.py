"""Small durable-write helpers for resumable pipeline commands."""
from __future__ import annotations
import json, os, tempfile
from pathlib import Path


def atomic_json(path, data, indent=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=indent)
            if indent is not None:
                f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        if path.exists():
            mode = path.stat().st_mode & 0o777
        else:
            mask = os.umask(0)
            os.umask(mask)
            mode = 0o666 & ~mask
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def journal_path(path):
    path = Path(path)
    return path.with_suffix(".jsonl")


def read_journal(path):
    """Read completed records; discard only an incomplete final line left by an interruption."""
    path = Path(path)
    if not path.exists():
        return []
    raw = path.read_bytes()
    records = []
    pos = 0
    lines = []
    start = 0
    while start < len(raw):
        end = raw.find(b"\n", start)
        end = len(raw) if end < 0 else end + 1
        lines.append(raw[start:end])
        start = end
    for i, line in enumerate(lines):
        try:
            if line.strip():
                records.append(json.loads(line.decode("utf-8")))
        except (UnicodeDecodeError, json.JSONDecodeError):
            if i == len(lines) - 1 and not line.endswith(b"\n"):
                with open(path, "r+b") as f:
                    f.truncate(pos)
                break
            raise SystemExit(f"corrupt checkpoint {path}, line {i + 1}; refusing to discard completed work")
        pos += len(line)
    else:
        if raw and not raw.endswith(b"\n"):
            with open(path, "ab") as f:
                f.write(b"\n")
    return records


def append_journal(path, record):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
