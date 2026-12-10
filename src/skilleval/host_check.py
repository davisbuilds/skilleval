"""Run one command on a candidate workspace inside the host solver sandbox."""

from __future__ import annotations

import secrets
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from skilleval import codex_host, evidence, runner
from skilleval.errors import SkillEvalError
from skilleval.execution_profiles import CODEX_HOST_SOLVER, ExecutionProfile
from skilleval.identity import file_digest
from skilleval.lifecycle import LifecycleInterruptedError, interrupt_scope
from skilleval.native_process import _execute_native
from skilleval.solver_environment import SolverEnvironment, install
from skilleval.task_transfer import _snapshot_files

KIND = "skilleval-host-check"
OUTPUT_LIMIT_BYTES = 8 * 1024 * 1024
_PROBE_SECONDS = 60

Files = list[tuple[str, bytes, bool]]


def _run_candidate(run: Path) -> tuple[dict[str, Any], Files]:
    from skilleval.judge import _run_files

    receipt, retained, artifacts = _run_files(run, mode="repair")
    links = evidence._parse_json(artifacts.get("evidence/filesystem-links.json", b"null"))
    if not isinstance(links, list) or any(
        not isinstance(row, dict) or str(row.get("path", "")).startswith("task/") for row in links
    ):
        raise SkillEvalError("host check candidate contains links or an incomplete link inventory")
    manifest = evidence._parse_json(retained["artifacts.json"])
    modes = {row["path"]: row["executable"] for row in manifest["entries"]}
    files = [
        (name[5:], raw, modes[name]) for name, raw in artifacts.items() if name.startswith("task/")
    ]
    return {
        "kind": "native-run",
        "sha256": file_digest(run / "native-run.json"),
        "artifacts_sha256": receipt["artifacts"]["sha256"],
        "input_sha256": receipt.get("input_digest"),
    }, files


def _write(root: Path, files: Files, reserved: tuple[str, ...] = ()) -> None:
    for name, data, executable in files:
        if any(name == entry or name.startswith(entry + "/") for entry in reserved):
            raise SkillEvalError("host check overlay collides with a prepared environment entry")
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        target.chmod(0o700 if executable else 0o600)


def _probe(prefix: list[str], variables: dict[str, str], work: Path, target: Path) -> str:
    marker = secrets.token_hex(16)
    target.write_text(marker)
    try:
        result = subprocess.run(
            [*prefix, "/bin/cat", str(target)],
            cwd=work,
            env=variables,
            capture_output=True,
            text=True,
            timeout=_PROBE_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    finally:
        target.unlink(missing_ok=True)
    if marker in result.stdout:
        return "allowed"
    if result.returncode != 0 and "Operation not permitted" in result.stderr:
        return "denied"
    return "unknown"


def run_host_check(
    output: Path,
    *,
    argv: list[str],
    codex_binary: Path,
    snapshot: Path | None = None,
    snapshot_sha256: str | None = None,
    run: Path | None = None,
    overlay: Path | None = None,
    overlay_sha256: str | None = None,
    environment: SolverEnvironment | None = None,
    timeout_seconds: int = 900,
    profile: ExecutionProfile = CODEX_HOST_SOLVER,
) -> dict[str, Any]:
    """Check a candidate with the same boundary, dependencies and variables a solver gets."""
    if (snapshot is None) == (run is None) or (snapshot is not None and not snapshot_sha256):
        raise SkillEvalError("host check needs exactly one candidate: a snapshot or a native run")
    if (overlay is None) != (overlay_sha256 is None):
        raise SkillEvalError("host check overlay needs its digest")
    if not argv or any(not isinstance(part, str) or not part or "\0" in part for part in argv):
        raise SkillEvalError("host check command is invalid")
    if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 3600:
        raise SkillEvalError("host check timeout must be 1 to 3600 seconds")
    binary = codex_binary.absolute()
    if run is not None:
        candidate, files = _run_candidate(run.absolute())
    else:
        assert snapshot is not None and snapshot_sha256 is not None
        _, files = _snapshot_files(snapshot, snapshot_sha256)
        candidate = {"kind": "snapshot", "sha256": snapshot_sha256}
    extra: Files = _snapshot_files(overlay, overlay_sha256)[1] if overlay and overlay_sha256 else []
    output.mkdir(mode=0o700)
    report: dict[str, Any] = {
        "schema_version": 1,
        "kind": KIND,
        "status": "incomplete",
        "passed": None,
        "argv": list(argv),
        "timeout_seconds": timeout_seconds,
        "candidate": candidate,
        "overlay_sha256": overlay_sha256,
        "overlay_paths": sorted(name for name, _, _ in extra),
        "solver_environment": environment.receipt() if environment else None,
        "execution_profile": profile.name,
        "codex_binary_sha256": file_digest(codex_host._binary(binary)),
        "check_source_sha256": file_digest(Path(__file__)),
        "boundary": {"outside_read": "unknown", "workspace_read": "unknown"},
        "inference_requests": 0,
        "cleanup_complete": False,
    }
    context: Path | None = None
    started = time.monotonic()
    try:
        with interrupt_scope():
            context = Path(tempfile.mkdtemp(prefix="agent-check-")).resolve()
            report["host_context_path"] = str(context)
            work = context / "work"
            work.mkdir(mode=0o700)
            _write(work, files)
            installed = install(environment, work) if environment else ()
            _write(work, extra, installed)
            prefix, variables = codex_host.sandbox_context(
                binary,
                work,
                context / "home",
                context / "codex-home",
                profile=profile,
                environment=environment,
            )
            runner._exclusive(
                output / "config.toml", (context / "codex-home/config.toml").read_bytes()
            )
            report["boundary"] = {
                "outside_read": _probe(prefix, variables, work, context / "outside-probe"),
                "workspace_read": _probe(prefix, variables, work, work / ".host-check-probe"),
            }
            if report["boundary"] != {"outside_read": "denied", "workspace_read": "allowed"}:
                raise SkillEvalError("host check sandbox boundary was not confirmed")
            stdin = context / "stdin"
            stdin.write_bytes(b"")
            process = _execute_native(
                [*prefix, *argv],
                variables,
                stdin,
                work,
                output,
                timeout_seconds,
                stream_limit_bytes=OUTPUT_LIMIT_BYTES,
                stdout_name="stdout.log",
            )
            report.update(
                returncode=process["returncode"],
                timed_out=process["timed_out"],
                output_limit_reached=process["output_limit_reached"],
                elapsed_seconds=process["agent_elapsed_seconds"],
                stdout={"path": "stdout.log", "sha256": file_digest(output / "stdout.log")},
                stderr={"path": "stderr.log", "sha256": file_digest(output / "stderr.log")},
                status="completed",
            )
            report["passed"] = (
                process["returncode"] == 0
                and not process["timed_out"]
                and not process["output_limit_reached"]
            )
    except (SkillEvalError, LifecycleInterruptedError, OSError, ValueError) as error:
        report["error"] = str(error) if isinstance(error, SkillEvalError) else type(error).__name__
        report["status"], report["passed"] = "incomplete", None
    finally:
        if context is not None:
            shutil.rmtree(context, ignore_errors=True)
            report["cleanup_complete"] = not context.exists()
            if not report["cleanup_complete"]:
                report["status"], report["passed"] = "incomplete", None
        report["total_seconds"] = time.monotonic() - started
        runner._exclusive(output / "host-check.json", runner._json(report))
    return report
