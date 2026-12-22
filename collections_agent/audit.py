"""Append-only, hash-chained audit log (one JSONL file per run).

Each entry stores the SHA-256 of the previous entry, so any edit or deletion
of an earlier line breaks the chain and `verify()` reports it.

Limitation: someone with write access could rebuild the entire chain. That is
why the head hash is printed in the run report and by `verify-log`: once it is
recorded somewhere else, a rebuilt log no longer matches it."""
from __future__ import annotations

import getpass
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

GENESIS = "0" * 64


def _hash(entry: dict) -> str:
    return hashlib.sha256(json.dumps(entry, sort_keys=True).encode()).hexdigest()


def _last_hash(path: Path) -> str:
    if not path.exists():
        return GENESIS
    lines = [l for l in path.read_text().splitlines() if l.strip()]
    return json.loads(lines[-1])["entry_hash"] if lines else GENESIS


def log(run_dir: Path, event: str, actor: str | None = None, **details) -> dict:
    path = Path(run_dir) / "audit_log.jsonl"
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "event": event,
        "actor": actor or getpass.getuser(),
        "details": details,
        "prev_hash": _last_hash(path),
    }
    entry["entry_hash"] = _hash(entry)
    with open(path, "a") as f:
        f.write(json.dumps(entry) + "\n")
    return entry


def verify(run_dir: Path) -> tuple[bool, str]:
    path = Path(run_dir) / "audit_log.jsonl"
    if not path.exists():
        return False, "no audit log"
    prev, n = GENESIS, 0
    for n, line in enumerate(path.read_text().splitlines(), 1):
        try:
            e = json.loads(line)
            stored = e.pop("entry_hash")
        except (ValueError, KeyError):
            return False, f"unreadable entry at line {n}"
        if e.get("prev_hash") != prev or _hash(e) != stored:
            return False, f"chain broken at line {n}"
        prev = stored
    return True, f"{n} entries, chain intact, head {prev[:16]}"


def events(run_dir: Path) -> list[dict]:
    path = Path(run_dir) / "audit_log.jsonl"
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def head_hash(run_dir: Path) -> str:
    """Hash of the newest entry. Record it outside the repo (run report, ticket,
    email) so that rebuilding the whole log from scratch is detectable."""
    return _last_hash(Path(run_dir) / "audit_log.jsonl")
