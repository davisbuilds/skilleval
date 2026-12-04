"""Operator-prepared dependency trees and toolchain reads for host solver attempts."""

from __future__ import annotations

import json
import os
import shutil
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from skilleval.errors import SkillEvalError
from skilleval.identity import file_digest, object_digest

VARIABLES = frozenset(
    {
        "GOFLAGS",
        "GOMODCACHE",
        "GOPROXY",
        "GOTOOLCHAIN",
        "GOWORK",
        "UV_NO_SYNC",
        "UV_OFFLINE",
        "UV_PYTHON_DOWNLOADS",
        "npm_config_offline",
        "PNPM_OFFLINE",
    }
)
_PROFILE_ROOTS = ("/opt/homebrew", "/usr/local", "/usr", "/bin")
_LAUNCHER_LIMIT = 1024 * 1024


@dataclass(frozen=True)
class SolverEnvironment:
    template: Path
    entries: tuple[str, ...]
    read_roots: tuple[str, ...]
    path: tuple[str, ...]
    variables: tuple[tuple[str, str], ...]
    entries_sha256: str
    digest: str

    def receipt(self) -> dict[str, Any]:
        return {
            "sha256": self.digest,
            "entries": list(self.entries),
            "entries_sha256": self.entries_sha256,
            "read_roots": list(self.read_roots),
            "path": list(self.path),
            "variables": dict(self.variables),
            "collection": "entries removed from the workspace before artifact collection",
        }


def _within(path: str, roots: tuple[str, ...]) -> bool:
    return any(path == root or path.startswith(root.rstrip("/") + "/") for root in roots)


def _read_root(value: object) -> str:
    home = str(Path.home().resolve())
    if not isinstance(value, str) or not value.startswith("/") or "\n" in value:
        raise SkillEvalError("solver environment read root must be an absolute path")
    path = Path(value)
    if (
        ".." in path.parts
        or not path.is_dir()
        or str(path.resolve()) != value.rstrip("/")
        or value.rstrip("/") in ("", home)
        or _within(home, (value,))
    ):
        raise SkillEvalError("solver environment read root must be an existing narrow directory")
    return value.rstrip("/")


def load(template: Path) -> SolverEnvironment:
    """Validate an environment declaration without executing anything from it."""
    template = template.absolute()
    if template.is_symlink() or not template.is_dir():
        raise SkillEvalError("solver environment template must be a directory")
    try:
        raw = (template / "environment.json").read_bytes()
        spec = json.loads(raw)
    except (OSError, ValueError):
        raise SkillEvalError("solver environment declaration is unreadable") from None
    if not isinstance(spec, dict) or spec.get("schema_version") != 1:
        raise SkillEvalError("solver environment schema version is unsupported")
    entries = spec.get("entries", [])
    if not isinstance(entries, list) or len(set(map(str, entries))) != len(entries):
        raise SkillEvalError("solver environment entry list is invalid")
    for entry in entries:
        relative = PurePosixPath(entry) if isinstance(entry, str) else None
        if (
            relative is None
            or relative.is_absolute()
            or ".." in relative.parts
            or str(relative) in (".", "")
            or str(relative) != entry
        ):
            raise SkillEvalError("solver environment entry must be a relative path")
        source = template / entry
        if source.is_symlink() or not source.is_dir():
            raise SkillEvalError("solver environment entry must be a prepared directory")
    roots = spec.get("read_roots", [])
    if not isinstance(roots, list):
        raise SkillEvalError("solver environment read root list is invalid")
    read_roots = tuple(_read_root(root) for root in roots)
    path = spec.get("path", [])
    if not isinstance(path, list) or any(
        not isinstance(item, str)
        or not item.startswith("/")
        or ":" in item
        or not _within(item, read_roots + _PROFILE_ROOTS)
        for item in path
    ):
        raise SkillEvalError("solver environment path must lie inside readable roots")
    variables = spec.get("variables", {})
    if not isinstance(variables, dict) or any(
        name not in VARIABLES or not isinstance(value, str) or "\n" in value or "\0" in value
        for name, value in variables.items()
    ):
        raise SkillEvalError("solver environment variable is not allowed")
    entries_sha256 = object_digest({entry: _entry_digest(template / entry) for entry in entries})
    return SolverEnvironment(
        template=template,
        entries=tuple(entries),
        read_roots=read_roots,
        path=tuple(path),
        variables=tuple(sorted(variables.items())),
        entries_sha256=entries_sha256,
        digest=object_digest({"declaration": spec, "entries_sha256": entries_sha256}),
    )


def _manifest(root: Path) -> list[list[Any]]:
    rows: list[list[Any]] = []
    for directory, names, files in os.walk(root, followlinks=False):
        names.sort()
        base = Path(directory)
        for name in sorted([*names, *files]):
            path = base / name
            info = path.lstat()
            relative = str(path.relative_to(root))
            if stat.S_ISLNK(info.st_mode):
                rows.append([relative, "link", os.readlink(path)])
            elif stat.S_ISDIR(info.st_mode):
                rows.append([relative, "dir", stat.S_IMODE(info.st_mode)])
            elif stat.S_ISREG(info.st_mode):
                rows.append([relative, "file", stat.S_IMODE(info.st_mode), file_digest(path)])
            else:
                raise SkillEvalError("solver environment entry holds a special file")
    return rows


def _entry_digest(root: Path) -> str:
    return object_digest(_manifest(root))


def _relocate(root: Path, old: bytes, new: bytes) -> None:
    for directory, _, files in os.walk(root, followlinks=False):
        launchers = Path(directory).name in ("bin", ".bin")
        for name in files:
            if not (launchers or name.endswith(".pth") or name.startswith("__editable__")):
                continue
            path = Path(directory) / name
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_size > _LAUNCHER_LIMIT:
                continue
            data = path.read_bytes()
            if old in data and b"\0" not in data:
                path.write_bytes(data.replace(old, new))


def install(environment: SolverEnvironment, work: Path) -> tuple[str, ...]:
    """Clone prepared entries into the workspace and point launchers at their new home."""
    old = str(environment.template).encode()
    new = str(work).encode()
    installed: list[str] = []
    observed: dict[str, str] = {}
    try:
        for entry in environment.entries:
            source = environment.template / entry
            target = work / entry
            if target.exists() or target.is_symlink():
                raise SkillEvalError("solver environment entry collides with task files")
            target.parent.mkdir(parents=True, exist_ok=True)
            installed.append(entry)
            try:
                subprocess.run(
                    ["/bin/cp", "-cR", str(source), str(target)],
                    check=True,
                    capture_output=True,
                    timeout=600,
                )
            except (OSError, subprocess.SubprocessError):
                _remove_entry(work, entry)
                shutil.copytree(source, target, symlinks=True)
            observed[entry] = _entry_digest(target)
            _relocate(target, old, new)
        if object_digest(observed) != environment.entries_sha256:
            raise SkillEvalError("solver environment entries changed since they were loaded")
    except BaseException:
        remove(work, installed)
        raise
    return tuple(installed)


def _remove_entry(work: Path, entry: str) -> bool:
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    *parents, name = PurePosixPath(entry).parts
    directory = os.open(work, flags)
    try:
        for part in parents:
            try:
                child = os.open(part, flags, dir_fd=directory)
            except FileNotFoundError:
                return True
            except OSError:
                return False
            os.close(directory)
            directory = child
        try:
            info = os.stat(name, dir_fd=directory, follow_symlinks=False)
        except FileNotFoundError:
            return True
        if stat.S_ISDIR(info.st_mode):
            shutil.rmtree(name, dir_fd=directory)
        else:
            os.unlink(name, dir_fd=directory)
        return True
    finally:
        os.close(directory)


def remove(work: Path, entries: tuple[str, ...] | list[str]) -> list[str]:
    """Delete installed entries without following links; return entries refused."""
    return [entry for entry in reversed(entries) if not _remove_entry(work, entry)][::-1]
