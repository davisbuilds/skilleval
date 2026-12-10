"""Fresh host-native Codex context and retained native observations."""

import json
import os
import platform
import re
import stat
import subprocess
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from skilleval.errors import SkillEvalError
from skilleval.execution_profiles import (
    CODEX_EFFORTS,
    CODEX_HOST,
    ExecutionProfile,
    HostReadIsolation,
)
from skilleval.harnesses.codex import codex_version_identity
from skilleval.identity import file_digest, object_digest
from skilleval.solver_environment import SolverEnvironment

EXECUTION_PROFILE = CODEX_HOST.name
_ROLLOUT = re.compile(r"sessions/\d{4}/\d{2}/\d{2}/rollout-[^/]+\.jsonl\Z")
_EXECUTION_SOURCES = (
    "codex_host.py",
    "execution_profiles.py",
    "codex_runner.py",
    "solver_environment.py",
    "native_process.py",
    "runner.py",
    "study.py",
    "evidence.py",
    "identity.py",
    "task_transfer.py",
    "treatments.py",
    "accounting.py",
    "budgets.py",
    "lifecycle.py",
    "harnesses/codex.py",
)


def _environment(
    home: Path,
    codex_home: Path,
    temporary: Path,
    profile: ExecutionProfile | None = None,
    environment: SolverEnvironment | None = None,
) -> dict[str, str]:
    path = (profile or CODEX_HOST).host_defaults().path
    variables = {
        "PATH": ":".join((*environment.path, path)) if environment else path,
        "HOME": str(home),
        "CODEX_HOME": str(codex_home),
        "TMPDIR": str(temporary),
        "LANG": "en_US.UTF-8",
        "LC_ALL": "en_US.UTF-8",
    }
    if environment is not None:
        variables.update(environment.variables)
        variables["GOCACHE"] = str(temporary / "go-build")
        variables["UV_CACHE_DIR"] = str(temporary / "uv-cache")
    return variables


def _binary(binary: Path) -> Path:
    try:
        resolved = binary.resolve(strict=True)
        if not resolved.is_file() or not os.access(resolved, os.X_OK):
            raise SkillEvalError("native Codex binary is not executable")
        return resolved
    except OSError as error:
        raise SkillEvalError("native Codex binary is unavailable") from error


def _probe(binary: Path, args: list[str], home: Path) -> str:
    try:
        result = subprocess.run(
            [str(binary), *args],
            capture_output=True,
            timeout=15,
            check=False,
            cwd=home,
            env=_environment(home, home / "codex-home", home),
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise SkillEvalError("native Codex identity probe failed") from error
    if result.returncode or len(result.stdout) > 128 * 1024:
        raise SkillEvalError("native Codex identity probe failed")
    return result.stdout.decode("utf-8", errors="strict").strip()


def _permission_tables(
    isolation: HostReadIsolation | None,
    codex_home: Path,
    network: bool,
    extra_reads: tuple[str, ...] = (),
) -> list[str]:
    if isolation is None:
        return []
    grants = {
        ":minimal": "read",
        ":workspace_roots": "write",
        ":tmpdir": "write",
        **dict.fromkeys(isolation.read_roots, "read"),
        **dict.fromkeys(extra_reads, "read"),
        **dict.fromkeys(isolation.denied, "deny"),
    }
    if (codex_home / "skills").is_dir():
        grants[str(codex_home / "skills")] = "read"
    name = isolation.permission_profile
    return [
        f"[permissions.{name}.filesystem]",
        *(f"{json.dumps(path)} = {json.dumps(access)}" for path, access in grants.items()),
        f"[permissions.{name}.network]",
        f"enabled = {json.dumps(network)}",
    ]


def host_identity(binary: Path, profile: ExecutionProfile | None = None) -> dict[str, Any]:
    """Fingerprint a native executable using only version/help subprocesses."""
    selected = profile or CODEX_HOST
    resolved = _binary(binary)
    before = file_digest(resolved)
    with tempfile.TemporaryDirectory(prefix="skilleval-codex-identity-") as root:
        home = Path(root)
        version = _probe(resolved, ["--version"], home)
        native_version = codex_version_identity(version)
        root_help = _probe(resolved, ["--help"], home)
        exec_help = _probe(resolved, ["exec", "--help"], home)
    if "--no-daemon" not in root_help or any(
        flag not in exec_help for flag in ("--approve-for-me", "--ignore-rules")
    ):
        raise SkillEvalError("native Codex lacks required host launch options")
    if before != file_digest(resolved):
        raise SkillEvalError("native Codex binary changed during identity probe")
    return {
        "execution_profile": selected.name,
        "hostname": platform.node().split(".")[0],
        "codex_binary": str(resolved),
        "binary_sha256": before,
        "codex_version": version,
        "native_version": native_version,
        "launch_policy_sha256": object_digest(selected.host_policy()),
        "execution_sources": {
            name: file_digest(Path(__file__).parent / name) for name in _EXECUTION_SOURCES
        },
    }


def sandbox_context(
    binary: Path,
    work: Path,
    home: Path,
    codex_home: Path,
    *,
    profile: ExecutionProfile,
    environment: SolverEnvironment | None = None,
) -> tuple[list[str], dict[str, str]]:
    """Prepare a fresh context that runs one command under the profile's sandbox."""
    isolation = profile.host_isolation
    if isolation is None:
        raise SkillEvalError("host sandbox requires a read-restricted profile")
    if any(not path.is_absolute() for path in (binary, work, home, codex_home)):
        raise SkillEvalError("native Codex host paths must be absolute")
    defaults = profile.host_defaults()
    resolved = _binary(binary)
    try:
        if not work.is_dir() or work.is_symlink() or os.path.lexists(home):
            raise SkillEvalError("native Codex requires a fresh private host home")
        if os.path.lexists(codex_home):
            raise SkillEvalError("native Codex home contains unrelated context")
        home.mkdir(mode=0o700)
        temporary = home / "tmp"
        temporary.mkdir(mode=0o700)
        codex_home.mkdir(mode=0o700, parents=True)
        config = "\n".join(
            (
                f"approval_policy = {json.dumps(defaults.approval_policy)}",
                f"sandbox_mode = {json.dumps(defaults.sandbox_mode)}",
                f"default_permissions = {json.dumps(isolation.permission_profile)}",
                "[sandbox_workspace_write]",
                f"network_access = {json.dumps(defaults.network_access)}",
                *_permission_tables(
                    isolation,
                    codex_home,
                    defaults.network_access,
                    environment.read_roots if environment else (),
                ),
                "",
            )
        )
        descriptor = os.open(
            codex_home / "config.toml", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(config)
    except OSError as error:
        raise SkillEvalError("native Codex fresh context could not be prepared") from error
    return [str(resolved), "sandbox", "--"], _environment(
        home, codex_home, temporary, profile, environment
    )


def launch_context(
    binary: Path,
    work: Path,
    home: Path,
    codex_home: Path,
    auth_path: Path,
    final_path: Path,
    *,
    model: str = "gpt-6.1-sol",
    effort: str = "high",
    web_search: bool = True,
    profile: ExecutionProfile | None = None,
    environment: SolverEnvironment | None = None,
) -> tuple[list[str], dict[str, str]]:
    """Prepare fresh context without reading or copying managed credentials."""
    selected = profile or CODEX_HOST
    defaults = selected.host_defaults()
    paths = (binary, work, home, codex_home, auth_path, final_path)
    if any(not path.is_absolute() for path in paths):
        raise SkillEvalError("native Codex host paths must be absolute")
    if not isinstance(model, str) or not model or len(model) > 128 or effort not in CODEX_EFFORTS:
        raise SkillEvalError("native Codex requires an explicit model and supported effort")
    if type(web_search) is not bool:
        raise SkillEvalError("native Codex web search selection must be boolean")
    isolation = selected.host_isolation
    if isolation is not None and web_search:
        raise SkillEvalError("read-restricted native Codex cannot enable web search")
    resolved = _binary(binary)
    try:
        if not work.is_dir() or work.is_symlink() or home.exists() or home.is_symlink():
            raise SkillEvalError("native Codex requires a fresh private host home")
        if not stat.S_ISREG(auth_path.lstat().st_mode):
            raise SkillEvalError("native Codex managed authentication must be a regular file")
        auth_target = auth_path.resolve(strict=True)
        if codex_home.is_symlink() or (
            codex_home.exists()
            and (not codex_home.is_dir() or any(p.name != "skills" for p in codex_home.iterdir()))
        ):
            raise SkillEvalError("native Codex home contains unrelated context")
        home.mkdir(mode=0o700)
        temporary = home / "tmp"
        temporary.mkdir(mode=0o700)
        codex_home.mkdir(mode=0o700, parents=True, exist_ok=True)
        config = "\n".join(
            (
                f"model = {json.dumps(model)}",
                f"model_reasoning_effort = {json.dumps(effort)}",
                f"service_tier = {json.dumps(defaults.service_tier)}",
                f"personality = {json.dumps(defaults.personality)}",
                f"approval_policy = {json.dumps(defaults.approval_policy)}",
                f"approvals_reviewer = {json.dumps(defaults.approvals_reviewer)}",
                f"sandbox_mode = {json.dumps(defaults.sandbox_mode)}",
                f'web_search = "{"live" if web_search else "disabled"}"',
                *(
                    [f"default_permissions = {json.dumps(isolation.permission_profile)}"]
                    if isolation is not None
                    else []
                ),
                "[sandbox_workspace_write]",
                f"network_access = {json.dumps(defaults.network_access)}",
                "[skills.bundled]",
                f"enabled = {json.dumps(defaults.bundled_skills)}",
                "[features]",
                *(f"{feature} = false" for feature in defaults.excluded_features),
                *(
                    _permission_tables(
                        isolation,
                        codex_home,
                        defaults.network_access,
                        environment.read_roots if environment else (),
                    )
                ),
                "",
            )
        )
        descriptor = os.open(
            codex_home / "config.toml", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(config)
        (codex_home / "auth.json").symlink_to(auth_target)
    except OSError as error:
        raise SkillEvalError("native Codex fresh context could not be prepared") from error
    return [
        str(resolved),
        *([] if defaults.shared_daemon else ["--no-daemon"]),
        "exec",
        "--json",
        *(["--approve-for-me"] if defaults.approvals_reviewer == "auto_review" else []),
        *(["--ignore-rules"] if defaults.ignore_rules else []),
        "--strict-config",
        "--skip-git-repo-check",
        "-C",
        str(work),
        "-m",
        model,
        "-o",
        str(final_path),
        "-",
    ], _environment(home, codex_home, temporary, selected, environment)


def collect_rollouts(
    codex_home: Path, *, max_bytes: int = 64 * 1024 * 1024, max_files: int = 1000
) -> dict[str, bytes]:
    """Read bounded regular native session JSONL files, excluding all auth state."""
    if max_bytes < 1 or max_files < 1:
        raise SkillEvalError("invalid native rollout collection limits")
    streams: dict[str, bytes] = {}
    total = 0
    sessions = codex_home / "sessions"
    if sessions.is_symlink():
        raise SkillEvalError("native sessions directory is a symlink")
    if not sessions.exists():
        return streams
    try:
        if not sessions.is_dir():
            raise SkillEvalError("native sessions path is not a directory")

        def fail(error: OSError) -> None:
            raise error

        for directory, directories, files in os.walk(sessions, followlinks=False, onerror=fail):
            root = Path(directory)
            if any((root / name).is_symlink() for name in directories):
                raise SkillEvalError("native rollout tree contains a directory symlink")
            for name in sorted(files):
                path = root / name
                relative = path.relative_to(codex_home).as_posix()
                if _ROLLOUT.fullmatch(relative) is None:
                    continue
                descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
                with os.fdopen(descriptor, "rb") as source:
                    if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                        raise SkillEvalError("native rollout is not a regular file")
                    raw = source.read(max_bytes - total + 1)
                total += len(raw)
                if total > max_bytes or len(streams) >= max_files:
                    raise SkillEvalError("native rollout collection limit exceeded")
                streams[relative] = raw
    except OSError as error:
        raise SkillEvalError("native rollout collection failed") from error
    return dict(sorted(streams.items()))


def summarize_rollouts(streams: Mapping[str, bytes]) -> dict[str, Any]:
    """Expose recorded settings without inferring complete retrieval visibility."""
    contexts: list[dict[str, Any]] = []
    metadata: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    histories: set[str] = set()
    counts: dict[str, int] = {}
    fields = (
        "turn_id",
        "cwd",
        "model",
        "effort",
        "approval_policy",
        "approvals_reviewer",
        "permission_profile",
        "sandbox_policy",
        "active_permission_profile",
    )
    meta_fields = (
        "id",
        "session_id",
        "parent_thread_id",
        "cli_version",
        "model_provider",
        "history_mode",
        "memory_mode",
        "source",
        "originator",
    )
    for name, raw in sorted(streams.items()):
        thread_id = None
        session_id = None
        for number, line in enumerate(raw.splitlines(), 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                if not isinstance(row, dict) or not isinstance(row.get("type"), str):
                    raise ValueError("expected a typed native rollout record")
                kind = row["type"]
                counts[kind] = counts.get(kind, 0) + 1
                payload = row.get("payload")
                if kind in {"turn_context", "session_meta"}:
                    if not isinstance(payload, dict):
                        raise ValueError("native settings record has no object payload")
                else:
                    continue
                if kind == "turn_context":
                    contexts.append(
                        {
                            "file": name,
                            "line": number,
                            "thread_id": thread_id,
                            "session_id": session_id,
                            "settings": {key: payload[key] for key in fields if key in payload},
                        }
                    )
                elif kind == "session_meta":
                    thread_id = payload.get("id")
                    session_id = payload.get("session_id")
                    metadata.append(
                        {
                            "file": name,
                            "line": number,
                            **{key: payload[key] for key in meta_fields if key in payload},
                        }
                    )
                    if isinstance(payload.get("history_mode"), str):
                        histories.add(payload["history_mode"])
            except (UnicodeDecodeError, ValueError) as error:
                errors.append({"file": name, "line": number, "error": str(error)})
    return {
        "turn_contexts": contexts,
        "session_metadata": metadata,
        "settings_status": "observed" if contexts else "missing",
        "observed_history_modes": sorted(histories),
        "record_counts": counts,
        "token_usage_record_count": counts.get("token_usage_record", 0),
        "retrieval_coverage": "unknown",
        "parse_errors": errors,
    }
