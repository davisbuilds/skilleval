"""Experiment classes, cross-entry references and whole-entry retirement.

References are found by scanning readable text for absolute store paths. Binary
files (images, archives) are counted but not searched, so a reference held only
inside an archive is invisible to this check.
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import shutil
import socket
import stat
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote

from skilleval.errors import SkillEvalError
from skilleval.evidence import _directory, _parse_json, _read_file
from skilleval.lifecycle import TICKET, TICKET_BYTES
from skilleval.storage import IDENTITY, MARKER, data_root

ENTRY_GROUPS = ("experiments", "captures", "images", "tools")
CLASSES = ("study", "scratch")
MANIFEST = "experiment.json"
RECEIPTS = "retirements.jsonl"
LOCK = ".study.lock"
SAFE_RMTREE = shutil.rmtree.avoids_symlink_attacks
NAME = r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}"
TARGET = re.compile(rf"({'|'.join(ENTRY_GROUPS)})/({NAME})")
CHUNK_BYTES = 1024 * 1024
OVERLAP_BYTES = 4096
WORD = rb"(?:[^/\s\"'`\\,;:()<>\[\]{}|]|\\u[0-9a-fA-F]{4}){1,128}"
COMPONENT = WORD + rb"(?: " + WORD + rb"){0,3}"


def _store(root: Path | None) -> Path:
    selected = data_root(root)
    with _directory(selected) as directory:
        try:
            raw, _ = _read_file(directory, MARKER, 1024)
        except FileNotFoundError:
            raise SkillEvalError("not an initialized skilleval data store") from None
    if _parse_json(raw) != IDENTITY:
        raise SkillEvalError("unsupported storage identity")
    return selected


def _manifest(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return None, "unindexed"
    if not stat.S_ISREG(info.st_mode) or info.st_size > 64 * 1024:
        return None, "invalid-manifest"
    try:
        value = _parse_json(path.read_bytes())
    except (SkillEvalError, OSError):
        return None, "invalid-manifest"
    dependencies = value.get("depends_on", []) if isinstance(value, dict) else None
    entry = value.get("entry") if isinstance(value, dict) else None
    if (
        not isinstance(value, dict)
        or value.get("schema_version") != 1
        or value.get("class") not in CLASSES
        or not isinstance(value.get("purpose"), str)
        or not value["purpose"].strip()
        or not (entry is None or (isinstance(entry, str) and ".." not in Path(entry).parts))
        or (isinstance(entry, str) and Path(entry).is_absolute())
        or not isinstance(dependencies, list)
        or not all(isinstance(item, str) and TARGET.fullmatch(item) for item in dependencies)
    ):
        return None, "invalid-manifest"
    return value, None


class _Scanner:
    def __init__(self, root: Path) -> None:
        self.roots = _spellings(root)
        self.base = root
        self.store = re.compile(
            rb"(?:"
            + rb"|".join(re.escape(item) for item in self.roots)
            + rb")/("
            + "|".join(ENTRY_GROUPS).encode()
            + rb")/("
            + NAME.encode()
            + rb")"
        )
        self.home = re.compile(
            rb"(?:"
            + rb"|".join(re.escape(item) for item in _spellings(Path.home()))
            + rb")(?:/"
            + COMPONENT
            + rb"){1,3}"
        )
        self.inodes: set[tuple[int, int]] = set()
        self.binary = 0
        self.unreadable: list[str] = []

    def entry(self, path: Path) -> dict[str, Any]:
        found: dict[str, Any] = {
            "files": 0,
            "bytes": 0,
            "apparent_bytes": 0,
            "stores": set(),
            "external": set(),
        }
        paths = [path] if not path.is_dir() else []
        if path.is_dir():
            for parent, directories, files in os.walk(path, onerror=self._failed):
                directories.sort()
                paths.extend(Path(parent) / name for name in sorted(files))
        for file in paths:
            try:
                info = os.lstat(file)
            except OSError:
                self.unreadable.append(str(file.relative_to(self.base)))
                continue
            if not stat.S_ISREG(info.st_mode):
                continue
            found["files"] += 1
            found["apparent_bytes"] += info.st_size
            if (info.st_dev, info.st_ino) not in self.inodes:
                self.inodes.add((info.st_dev, info.st_ino))
                found["bytes"] += info.st_blocks * 512
            try:
                self._scan(file, found)
            except OSError:
                self.unreadable.append(str(file.relative_to(self.base)))
        return found

    def _failed(self, error: OSError) -> None:
        self.unreadable.append(str(Path(error.filename).relative_to(self.base)))

    def _scan(self, file: Path, found: dict[str, Any]) -> None:
        descriptor = os.open(file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, "rb") as stream:
            buffer = stream.read(CHUNK_BYTES)
            if b"\0" in buffer:
                self.binary += 1
                return
            while True:
                chunk = stream.read(CHUNK_BYTES)
                final = not chunk
                buffer += chunk
                limit = len(buffer) if final else len(buffer) - OVERLAP_BYTES
                for match in self.store.finditer(buffer):
                    if match.start() < limit:
                        found["stores"].add(f"{match[1].decode()}/{match[2].decode()}")
                for match in self.home.finditer(buffer):
                    if match.start() < limit and not buffer.startswith(self.roots, match.start()):
                        found["external"].add(os.fsdecode(match[0]))
                if final:
                    return
                buffer = buffer[-OVERLAP_BYTES:]


def _spellings(path: Path) -> tuple[bytes, ...]:
    forms = (os.fsencode(path), quote(str(path)).encode(), json.dumps(str(path))[1:-1].encode())
    return tuple(dict.fromkeys(forms))


def _existing(locator: str) -> str | None:
    candidate = locator
    while not os.path.lexists(candidate):
        cut = candidate.rfind(" ")
        if cut < 0:
            return None
        candidate = candidate[:cut]
    return str(Path(candidate))


def _prefix(raw: str) -> str:
    decoded = raw
    if "\\u" in raw:
        with suppress(ValueError):
            decoded = json.loads(f'"{raw}"')
    unquoted = unquote(decoded)
    for form in dict.fromkeys((decoded, unquoted, raw)):
        if found := _existing(form):
            return found
    return str(Path(unquoted.split(" ", 1)[0]))


def _entries(root: Path) -> list[tuple[str, Path]]:
    entries: list[tuple[str, Path]] = []
    for group in ENTRY_GROUPS:
        base = root / group
        if base.is_dir() and not base.is_symlink():
            entries.extend((f"{group}/{child.name}", child) for child in sorted(base.iterdir()))
    return entries


def store_status(root: Path | None = None) -> dict[str, Any]:
    """Describe every store entry, its consumers and locators outside the store."""
    selected = _store(root)
    scanner = _Scanner(selected)
    issues: list[dict[str, str]] = []
    rows: dict[str, dict[str, Any]] = {}
    consumers: dict[str, set[str]] = {}
    outside: dict[str, set[str]] = {}
    for label, path in _entries(selected):
        if path.is_symlink():
            issues.append({"entry": label, "issue": "symlink-not-scanned"})
            continue
        value, issue = (None, None)
        if label.startswith("experiments/"):
            value, issue = _manifest(path / MANIFEST)
            if issue:
                issues.append({"entry": label, "issue": issue})
        found = scanner.entry(path)
        dependencies = sorted(set((value or {}).get("depends_on", [])))
        for target in {*found["stores"], *dependencies} - {label}:
            consumers.setdefault(target, set()).add(label)
        for locator in found["external"]:
            prefix = _prefix(locator)
            outside.setdefault(prefix, set()).add(label)
        rows[label] = {
            "entry": label,
            "class": (value or {}).get("class"),
            "purpose": (value or {}).get("purpose"),
            "entry_report": (value or {}).get("entry"),
            "depends_on": dependencies,
            "files": found["files"],
            "bytes": found["bytes"],
            "apparent_bytes": found["apparent_bytes"],
            "external_prefixes": sorted({_prefix(p) for p in found["external"]}),
        }
    for label, row in rows.items():
        row["referenced_by"] = sorted(consumers.get(label, set()))
        for dependency in row["depends_on"]:
            if dependency not in rows:
                issues.append({"entry": label, "issue": f"missing-dependency:{dependency}"})
    totals: dict[str, int] = dict.fromkeys(ENTRY_GROUPS, 0)
    for label, row in rows.items():
        totals[label.split("/", 1)[0]] += row["bytes"]
    return {
        "status": "ok",
        "kind": "skilleval-store-status",
        "root": str(selected),
        "host": socket.gethostname().split(".")[0],
        "totals": totals,
        "entries": list(rows.values()),
        "external_locators": [
            {"prefix": prefix, "exists": os.path.lexists(prefix), "referenced_by": sorted(labels)}
            for prefix, labels in sorted(outside.items())
        ],
        "issues": issues,
        "skipped_binary_files": scanner.binary,
        "unreadable_files": sorted(scanner.unreadable),
    }


def _unrecovered(ticket: Path) -> bool:
    try:
        descriptor = os.open(ticket, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, "rb") as stream:
            record = _parse_json(stream.read(TICKET_BYTES + 1))
    except (OSError, SkillEvalError):
        return True
    if not isinstance(record, dict) or record.get("kind") != "skilleval-lifecycle-recovery":
        return False
    home = record.get("runtime_home")
    return (
        record.get("cleanup_complete") is not True
        or record.get("runtime_home_removed") is not True
        or not isinstance(home, str)
        or os.path.lexists(home)
    )


def _activity(path: Path, holds: list[int]) -> tuple[list[str], list[str], list[str]]:
    held: list[str] = []
    unrecovered: list[str] = []
    unreadable: list[str] = []

    def failed(error: OSError) -> None:
        unreadable.append(str(Path(error.filename).relative_to(path)))

    for parent, directories, files in os.walk(path, onerror=failed):
        directories.sort()
        if TICKET in files and _unrecovered(Path(parent) / TICKET):
            unrecovered.append(str((Path(parent) / TICKET).relative_to(path)))
        if LOCK not in files:
            continue
        lock = Path(parent) / LOCK
        descriptor = os.open(lock, os.O_RDWR | os.O_NOFOLLOW)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(descriptor)
            held.append(str(lock.relative_to(path)))
        else:
            holds.append(descriptor)
    return held, unrecovered, unreadable


def _append_receipt(root: Path, record: dict[str, Any]) -> None:
    with _directory(root / "audits") as directory:
        descriptor = os.open(
            RECEIPTS,
            os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW,
            0o600,
            dir_fd=directory,
        )
        with os.fdopen(descriptor, "ab") as stream:
            stream.write(json.dumps(record, sort_keys=True, ensure_ascii=False).encode() + b"\n")
            stream.flush()
            os.fsync(stream.fileno())


def retire(
    target: str, reason: str, *, apply: bool = False, root: Path | None = None
) -> dict[str, Any]:
    """Preview or delete one unreferenced store entry and append its receipt."""
    if not reason.strip():
        raise SkillEvalError("a retirement reason is required")
    if not TARGET.fullmatch(target):
        raise SkillEvalError("target must be GROUP/NAME in experiments, captures, images or tools")
    selected = _store(root)
    path = selected / target
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        raise SkillEvalError("retirement target does not exist") from None
    if stat.S_ISLNK(info.st_mode):
        raise SkillEvalError("retirement target must not be a symlink")
    holds: list[int] = []
    try:
        return _retire(selected, target, reason.strip(), info, apply, holds)
    finally:
        for descriptor in holds:
            os.close(descriptor)


def _retire(
    selected: Path, target: str, reason: str, info: os.stat_result, apply: bool, holds: list[int]
) -> dict[str, Any]:
    path = selected / target
    directory = stat.S_ISDIR(info.st_mode)
    running, unrecovered, inside = _activity(path, holds) if directory else ([], [], [])
    status = store_status(selected)
    row = next(item for item in status["entries"] if item["entry"] == target)
    unreadable = sorted({*status["unreadable_files"], *(f"{target}/{item}" for item in inside)})
    blocked = bool(row["referenced_by"] or running or unrecovered or unreadable)
    result = {
        "status": "blocked" if blocked else "eligible",
        "kind": "skilleval-store-retirement",
        "entry": target,
        "class": row["class"],
        "purpose": row["purpose"],
        "reason": reason,
        "files": row["files"],
        "bytes": row["bytes"],
        "referenced_by": row["referenced_by"],
        "running": running,
        "unrecovered": unrecovered,
        "unreadable": unreadable,
        "external_prefixes": row["external_prefixes"],
        "skipped_binary_files": status["skipped_binary_files"],
        "applied": False,
    }
    if blocked or not apply:
        return result
    if not SAFE_RMTREE:
        raise SkillEvalError("this platform cannot delete a tree without following links")
    receipt = {
        key: result[key]
        for key in ("entry", "class", "purpose", "reason", "files", "bytes", "external_prefixes")
    }
    receipt |= {
        "host": status["host"],
        "retired_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    _append_receipt(selected, receipt | {"status": "retiring"})
    try:
        if directory:
            shutil.rmtree(path)
        else:
            os.unlink(path)
    except OSError:
        _append_receipt(selected, receipt | {"status": "partial"})
        raise SkillEvalError("retirement stopped partway; a partial receipt was recorded") from None
    _append_receipt(selected, receipt | {"status": "retired"})
    return result | {"status": "retired", "applied": True}
